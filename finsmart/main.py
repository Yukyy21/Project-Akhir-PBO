"""Entry point aplikasi desktop FinSmart."""

from finsmart.app import create_application


def main() -> int:
    """Menjalankan aplikasi desktop."""
    return create_application().run()


if __name__ == "__main__":
    raise SystemExit(main())
