import gspread
import os
from ui.shared import get_persisted_value

class ConnexionSheet:
    def __init__(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        json_file = get_persisted_value("path_to_google_service_account", "")
        sheet_key = get_persisted_value("key_google_sheet", "")
        json_path = os.path.join(base_dir, json_file)

        if not os.path.isfile(json_path):
            raise FileNotFoundError(f"Google Service Account introuvable : {json_path}")
            
        self.client = gspread.service_account(filename=json_path)
        self.spreadsheet = self.client.open_by_key(sheet_key)

        self.players_sheet = self.spreadsheet.worksheet("joueurs")
        self.sanction_sheet = self.spreadsheet.worksheet("sanction")

        print(f"Connexion réussie : {self.spreadsheet.title}, onglet : {self.players_sheet.title}")


    def add_sanction(self, playfabid, name, type, moderator,duree, date, reason,note=None):
        search = self.players_sheet.findall(playfabid)
        if not search:
            self.players_sheet.append_row([playfabid, name, 1,note])
            self.sanction_sheet.append_row([playfabid, name, type, moderator, duree, date, reason])
        
        else:
            research_ns = self.players_sheet.find(playfabid, in_column=1)
            if research_ns:
                research_ns2 = self.players_sheet.cell(research_ns.row, 3).value
                update_ns = self.players_sheet.update_cell(research_ns.row, 3, int(research_ns2 or 0) + 1)
                self.sanction_sheet.append_row([playfabid, name, type, moderator, duree, date, reason])

        return "Sanction ajoutée avec succès."

    def add_player_note(self, playfabid, name,note):
        search = self.players_sheet.find(playfabid)
        if not search:
            self.players_sheet.append_row([playfabid, name, 0,note])
        else:

            research_note2 = self.players_sheet.update_cell(search.row, 4, note)

        return "note ajoutée avec succès."

    def get_player_history(self, playfabid):
        player = self.players_sheet.find(playfabid, in_column=1)
        if not player:
            print("Joueur introuvable.")
            return None

        nombre_sanctions = self.players_sheet.cell(player.row, 3).value
        notes = self.players_sheet.cell(player.row, 4).value
        search = self.sanction_sheet.findall(playfabid, in_column=1)

        history = []

        for cell in search:
            row = self.sanction_sheet.row_values(cell.row)

            sanction = {"PlayFabID": row[0],"Player": row[1],"Type": row[2],"Moderator": row[3],"Durée": row[4], "Date": row[5], "Reason": row[6]}

            history.append(sanction)


        return {"PlayFabID": playfabid,"NombreSanctions": int(nombre_sanctions or 0),"Notes": notes or "","Sanctions": history}

    def get_all_sanctions(self):
        rows = self.sanction_sheet.get_all_values()
        history = []

        for row in rows[1:]:
            if not row or not row[0]:
                continue

            history.append({"PlayFabID": row[0],"Player": row[1] if len(row) > 1 else "","Type": row[2] if len(row) > 2 else "","Moderator": row[3] if len(row) > 3 else "","Duration": row[4] if len(row) > 4 else "","Date": row[5] if len(row) > 5 else "","Reason": row[6] if len(row) > 6 else ""})

        return history