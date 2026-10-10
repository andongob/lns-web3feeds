import gspread
from oauth2client.service_account import ServiceAccountCredentials


class SheetsClient:
    def __init__(self, sheet_key: str, sheet_name: str, credentials_path: str):
        self.sheet_key = sheet_key
        self.sheet_name = sheet_name
        self.credentials_path = credentials_path

    def read_base_urls(self) -> list[str]:
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_name(self.credentials_path, scope)
        client = gspread.authorize(creds)
        sheet = client.open_by_key(self.sheet_key).worksheet(self.sheet_name)
        return [url.strip() for url in sheet.col_values(1)[1:] if url.strip()]

