from sqlalchemy import select

from app.core.database import get_db
from app.model.models import Book

BOOKS = [
    ("Suç ve Ceza", "Fyodor Dostoyevski"),
    ("Karamazov Kardeşler", "Fyodor Dostoyevski"),
    ("Budala", "Fyodor Dostoyevski"),
    ("Yeraltından Notlar", "Fyodor Dostoyevski"),
    ("Beyaz Geceler", "Fyodor Dostoyevski"),
    ("Kumarbaz", "Fyodor Dostoyevski"),
    ("Savaş ve Barış", "Lev Tolstoy"),
    ("Anna Karenina", "Lev Tolstoy"),
    ("İnsan Ne ile Yaşar?", "Lev Tolstoy"),
    ("İvan İlyiç'in Ölümü", "Lev Tolstoy"),
    ("1984", "George Orwell"),
    ("Hayvan Çiftliği", "George Orwell"),
    ("Dönüşüm", "Franz Kafka"),
    ("Dava", "Franz Kafka"),
    ("Şato", "Franz Kafka"),
    ("Yabancı", "Albert Camus"),
    ("Veba", "Albert Camus"),
    ("Düşüş", "Albert Camus"),
    ("Sefiller", "Victor Hugo"),
    ("Notre Dame'ın Kamburu", "Victor Hugo"),
    ("Monte Kristo Kontu", "Alexandre Dumas"),
    ("Üç Silahşörler", "Alexandre Dumas"),
    ("Küçük Prens", "Antoine de Saint-Exupéry"),
    ("Simyacı", "Paulo Coelho"),
    ("Veronika Ölmek İstiyor", "Paulo Coelho"),
    ("Kürk Mantolu Madonna", "Sabahattin Ali"),
    ("Kuyucaklı Yusuf", "Sabahattin Ali"),
    ("İçimizdeki Şeytan", "Sabahattin Ali"),
    ("Tutunamayanlar", "Oğuz Atay"),
    ("Tehlikeli Oyunlar", "Oğuz Atay"),
    ("Saatleri Ayarlama Enstitüsü", "Ahmet Hamdi Tanpınar"),
    ("Huzur", "Ahmet Hamdi Tanpınar"),
    ("İnce Memed", "Yaşar Kemal"),
    ("Yer Demir Gök Bakır", "Yaşar Kemal"),
    ("Ağrı Dağı Efsanesi", "Yaşar Kemal"),
    ("Çalıkuşu", "Reşat Nuri Güntekin"),
    ("Yaprak Dökümü", "Reşat Nuri Güntekin"),
    ("Ateşten Gömlek", "Halide Edib Adıvar"),
    ("Sinekli Bakkal", "Halide Edib Adıvar"),
    ("Kırmızı Pazartesi", "Gabriel García Márquez"),
    ("Yüzyıllık Yalnızlık", "Gabriel García Márquez"),
    ("Kolera Günlerinde Aşk", "Gabriel García Márquez"),
    ("Cesur Yeni Dünya", "Aldous Huxley"),
    ("Fahrenheit 451", "Ray Bradbury"),
    ("Dune", "Frank Herbert"),
    ("Dune Mesihi", "Frank Herbert"),
    ("Hobbit", "J. R. R. Tolkien"),
    ("Yüzük Kardeşliği", "J. R. R. Tolkien"),
    ("Gurur ve Önyargı", "Jane Austen"),
    ("Emma", "Jane Austen"),
]


def seed_database() -> None:
    with get_db() as db, db.begin():
        existing = {(name, author) for name, author in db.execute(select(Book.name, Book.author))}
        new_books = [
            Book(name=title, author=author)
            for title, author in BOOKS
            if (title, author) not in existing
        ]
        db.add_all(new_books)

    print(f"Added {len(new_books)} catalog books.")


if __name__ == "__main__":
    seed_database()
