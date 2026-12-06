CENTURION AI — Installation
Python 3 erforderlich, keine zusätzlichen Bibliotheken.
Linux/macOS: im entpackten Ordner ausführen:
export CENTURION_PASSWORD='ein-langes-eigenes-passwort'
export OPENAI_API_KEY='dein-api-schluessel'
python3 server.py
Windows PowerShell: $env:CENTURION_PASSWORD='...' und $env:OPENAI_API_KEY='...' ; python server.py
Browser: http://localhost:8000 — Benutzer commander, eigenes Passwort.
Für Zugriff von überall: auf einem eigenen Server mit dauerhaftem Speicher betreiben, HTTPS-Reverse-Proxy einrichten und direkten HTTP-Port nicht öffentlich freigeben. CENTURION_DB kann auf einen persistenten Pfad gesetzt werden. PORT und OPENAI_MODEL sind optional. API-Nutzung wird separat abgerechnet. Schlüssel niemals in index.html eintragen.
Backup: JSON-Export im Dashboard sowie regelmäßige SQLite-Backups. Ein gemeinsamer privater Workspace; keine Mehrbenutzerverwaltung. Geräte sehen Serverdaten beim Neuladen; parallele Änderungen können sich überschreiben. KI-Chatverlauf ist nur während der geöffneten Sitzung vorhanden. KI erhält Dashboard-Daten bei jeder Anfrage. Keine Dokumentuploads in dieser Version.
