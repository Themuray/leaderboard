import os
from frameioclient import FrameioClient
import yagmail

# --- Frame.io API Token ---
FRAMEIO_API_TOKEN = "DEIN_FRAMEIO_API_TOKEN"

# --- E-Mail Setup ---
EMAIL_SENDER = "dein.email@gmail.com"
EMAIL_PASSWORD = "app_password"  # Gmail App-Passwort oder SMTP-Passwort
EMAIL_SMTP = "smtp.gmail.com"
EMAIL_PORT = 587

# --- Funktion: Upload Video + Freigabe-Link ---
def upload_video_frameio(file_path, project_name="Rennvideos", user_email=None):
    client = FrameioClient(FRAMEIO_API_TOKEN)

    # 1. Projekt abrufen / erstellen
    projects = client.get_projects()
    project = next((p for p in projects if p['name'] == project_name), None)
    if not project:
        project = client.create_project(project_name)
        print(f"Projekt '{project_name}' erstellt.")
    project_id = project['id']

    # 2. Ordner im Projekt erstellen (optional, z.B. pro Rennfahrer)
    folder_name = os.path.splitext(os.path.basename(file_path))[0]
    folder = client.create_folder(project_id, folder_name)
    folder_id = folder['id']

    # 3. Video hochladen
    asset = client.upload_asset(project_id, folder_id, file_path)
    asset_id = asset['id']
    print(f"✅ Video hochgeladen: {file_path}")

    # 4. Freigabe-Link generieren
    share = client.create_share(asset_id, message="Dein persönliches Rennvideo 🚴")
    share_url = share['url']
    print(f"📥 Freigabe-Link: {share_url}")

    # 5. Optional: E-Mail verschicken
    if user_email:
        yag = yagmail.SMTP(EMAIL_SENDER, EMAIL_PASSWORD)
        subject = "Dein Rennvideo ist fertig!"
        contents = f"Hallo,\n\nDein Rennvideo ist fertig und kann hier angeschaut/heruntergeladen werden:\n{share_url}\n\nViel Spaß!\n"
        yag.send(user_email, subject, contents)
        print(f"📧 Link an {user_email} gesendet.")

    return share_url

# --- Beispielaufruf ---
if __name__ == "__main__":
    video_file = "rennvideo_user123.mp4"
    user_email = "fahrer@example.com"  # E-Mail aus Formular/n8n
    link = upload_video_frameio(video_file, project_name="Rennvideos", user_email=user_email)
