# HF01 QA only: make mimetypes answer like a Windows registry with HKCR\.js "Content Type" = text/plain.
import mimetypes
mimetypes.init()
for ext in (".js", ".mjs", ".css", ".json"):
    mimetypes.add_type("text/plain", ext)
