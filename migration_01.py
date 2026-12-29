"""Initialize or update the database schema."""
from db import initialize_database


def main():
    initialize_database()
    print("Banco de dados inicializado/atualizado.")


if __name__ == "__main__":
    main()