from langgraph.checkpoint.postgres import PostgresSaver

from app.config.config import checkpoint_db_uri


def setup_checkpoints() -> None:
    with PostgresSaver.from_conn_string(checkpoint_db_uri()) as saver:
        saver.setup()


if __name__ == "__main__":
    setup_checkpoints()
