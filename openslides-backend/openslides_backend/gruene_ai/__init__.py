"""
GRUENE (Wunsch 13): KI-Schnittstelle (MCP). Eine KI steuert OpenSlides mit
den Rechten eines Superadmins über den Endpunkt /system/mcp.

- server.py: HTTP und JSON-RPC (Model Context Protocol)
- access.py: Prüfung des Schlüssels
- tools.py: die Werkzeuge der KI
- guard.py: was die KI nie sieht und nie tun darf

Beschreibung für Nutzer*innen: gruene/docs/05-eigene-funktionen.md,
Abschnitt "KI-Schnittstelle (MCP)".
"""
