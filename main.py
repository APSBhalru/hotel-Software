"""Hotel Management System — application entry point."""

from ui.app import HotelManagementApp


def main() -> None:
    app = HotelManagementApp()
    app.run()


if __name__ == "__main__":
    main()
