import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from sqlalchemy import func, select

from app.agent.agent import build_agent
from app.config.config import database_url
from app.core.database import get_db, get_engine
from app.library_api import app
from app.model.loan_action import LoanAction
from app.model.models import Book, BookStatus, User
from app.service.book_service import apply_loan_action
from app.service.conversation_service import lock_conversation
from app.setup_checkpoints import setup_checkpoints
from tests.test_graph import ScriptedModel, tool_call


@pytest.fixture(scope="module", autouse=True)
def database():
    test_url = os.getenv("TEST_DATABASE_URL")
    if not test_url:
        pytest.skip("Set TEST_DATABASE_URL to an isolated PostgreSQL database.")
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("DATABASE_URL", test_url)
        monkeypatch.delenv("CHECKPOINT_DB_URI", raising=False)
        monkeypatch.setenv("JWT_SECRET_KEY", uuid4().hex + uuid4().hex)
        database_url.cache_clear()
        get_engine.cache_clear()
        command.upgrade(Config("alembic.ini"), "head")
        setup_checkpoints()
        try:
            yield
        finally:
            get_engine().dispose()
            get_engine.cache_clear()
            database_url.cache_clear()


def create_book():
    with get_db() as db, db.begin():
        book = Book(name="Dune", author="Frank Herbert")
        db.add(book)
        db.flush()
        return book.id


def account(client):
    username = f"reader-{uuid4().hex[:10]}"
    password = "library-test-password"
    response = client.post("/auth/register", json={"username": username, "password": password})
    assert response.status_code == 201, response.text
    token = client.post("/auth/token", data={"username": username, "password": password})
    assert token.status_code == 200, token.text
    return response.json()["id"], {"Authorization": "Bearer " + token.json()["access_token"]}


def replace_model(model):
    app.state.library_agent = build_agent(app.state.library_agent.checkpointer, model)


def test_conversation_selection_and_approval_persist_after_restart():
    book_id = create_book()
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        owner_id, owner = account(client)
        _, stranger = account(client)
        assert client.get("/conversations").status_code == 401
        response = client.post("/conversations", headers=owner, json={"title": "Dune"})
        path = "/conversations/" + response.json()["id"]
        replace_model(
            ScriptedModel(
                AIMessage(content="", tool_calls=[tool_call("select_book", book_id=book_id)]),
                AIMessage(content="Dune is selected."),
                AIMessage(content="", tool_calls=[tool_call("borrow_book", book_id=book_id)]),
            )
        )
        selection = client.post(path + "/messages", json={"message": "Select Dune"}, headers=owner)
        assert selection.status_code == 200, selection.text
        assert selection.json()["selected_book_id"] == book_id
        pending = client.post(path + "/messages", json={"message": "Borrow it"}, headers=owner)
        assert pending.status_code == 200, pending.text
        pending_data = pending.json()
        assert pending_data["status"] == "approval_required"
        assert pending_data["approval"]["book_id"] == book_id
        with get_db() as db:
            assert db.get(Book, book_id).book_status == BookStatus.AVAILABLE

    with TestClient(app) as client:
        replace_model(ScriptedModel())
        assert client.get(path + "/status", headers=owner).json() == pending_data
        approval = {"approval_id": pending_data["approval"]["id"], "decision": "approve"}
        assert client.post(path + "/approval", json=approval, headers=stranger).status_code == 404
        assert client.get(path + "/messages", headers=stranger).status_code == 404
        assert (
            client.post(path + "/messages", json={"message": "Hello"}, headers=owner).status_code
            == 409
        )
        completed = client.post(path + "/approval", json=approval, headers=owner)
        assert completed.status_code == 200, completed.text
        assert completed.json()["loan_result"]["success"]
        assert client.post(path + "/approval", json=approval, headers=owner).status_code == 409
        history = client.get(path + "/messages", headers=owner).json()
        assert [message["role"] for message in history] == [
            "user",
            "assistant",
            "user",
            "assistant",
        ]
        with get_db() as db:
            assert db.get(Book, book_id).user_id == owner_id
            assert db.scalar(select(func.count()).where(LoanAction.book_id == book_id)) == 1

        replace_model(
            ScriptedModel(
                AIMessage(content="", tool_calls=[tool_call("unborrow_book", book_id=book_id)])
            )
        )
        returning = client.post(path + "/messages", json={"message": "Return it"}, headers=owner)
        assert returning.status_code == 200, returning.text
        proposal = returning.json()["approval"]
        assert proposal["action"] == "return"
        returned = client.post(
            path + "/approval",
            headers=owner,
            json={"approval_id": proposal["id"], "decision": "approve"},
        )
        assert returned.status_code == 200, returned.text
        assert returned.json()["loan_result"]["success"]
        with get_db() as db:
            assert db.get(Book, book_id).book_status == BookStatus.AVAILABLE


def test_model_error_is_retriable_and_thread_mutations_are_serialized():
    with TestClient(app) as client:
        owner_id, owner = account(client)
        response = client.post("/conversations", headers=owner, json={})
        from uuid import UUID

        conversation_id = UUID(response.json()["id"])
        path = f"/conversations/{conversation_id}"
        replace_model(ScriptedModel(TimeoutError("Model timeout"), AIMessage(content="Recovered.")))
        with lock_conversation(owner_id, conversation_id):
            assert (
                client.post(
                    path + "/messages", headers=owner, json={"message": "Hello"}
                ).status_code
                == 409
            )
        failed = client.post(path + "/messages", headers=owner, json={"message": "Hello"})
        assert failed.status_code == 503
        assert client.get(path + "/status", headers=owner).json()["status"] == "retry_available"
        retried = client.post(path + "/retry", headers=owner)
        assert retried.json()["message"] == "Recovered."
        assert len(client.get(path + "/messages", headers=owner).json()) == 2


def test_competing_loans_and_idempotent_replay():
    book_id = create_book()
    with get_db() as db, db.begin():
        users = [User(username=f"reader-{uuid4().hex}", password_hash="fixture") for _ in range(2)]
        db.add_all(users)
        db.flush()
        user_ids = [user.id for user in users]
    operations = [uuid4(), uuid4()]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(
                lambda pair: apply_loan_action(pair[0], book_id, "borrow", pair[1]),
                zip(user_ids, operations, strict=True),
            )
        )
    assert sum(result["success"] for result in results) == 1
    winner = next(index for index, result in enumerate(results) if result["success"])
    assert not apply_loan_action(user_ids[1 - winner], book_id, "return", uuid4())["success"]
    assert apply_loan_action(user_ids[winner], book_id, "return", uuid4())["success"]
    assert (
        apply_loan_action(user_ids[winner], book_id, "borrow", operations[winner])
        == results[winner]
    )
    with get_db() as db:
        assert db.get(Book, book_id).book_status == BookStatus.AVAILABLE
