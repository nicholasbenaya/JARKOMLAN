#!/bin/sh

BODY=""
if [ "$REQUEST_METHOD" = "POST" ] && [ -n "$CONTENT_LENGTH" ]; then
  LEN="$CONTENT_LENGTH"
  case "$LEN" in
    ''|*[!0-9]*) LEN=0 ;;
  esac
  if [ "$LEN" -gt 1024 ]; then
    LEN=1024
  fi
  if [ "$LEN" -gt 0 ]; then
    BODY=$(dd bs=1 count="$LEN" 2>/dev/null)
  fi
fi

# Escape HTML special characters before reflecting input
SAFE_BODY=$(printf '%s' "$BODY" | sed "s/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g; s/\"/\&quot;/g; s/'/\&#39;/g")
if [ -z "$SAFE_BODY" ]; then
  SAFE_BODY="(kosong - kirim request POST dari halaman utama)"
fi

if [ "$HTTPS" = "on" ]; then
  PROTO="HTTPS (Terenkripsi TLS)"
  STATUS_CLASS="https"
else
  PROTO="HTTP (Plaintext)"
  STATUS_CLASS="http"
fi

PORT="${SERVER_PORT:-unknown}"
CLIENT_IP="${REMOTE_ADDR:-unknown}"

printf 'Content-Type: text/html; charset=utf-8\r\n\r\n'
cat <<EOF
<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Hasil Pengiriman POST - JARKOMLAN</title>
  <style>
    body {
      margin: 0;
      padding: 24px 16px;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: #f8f7f4;
      color: #1c1917;
      line-height: 1.55;
    }
    main {
      max-width: 680px;
      margin: 0 auto;
      background: #ffffff;
      border: 1px solid #d6d3d1;
      border-radius: 8px;
      padding: 24px;
    }
    h1 { margin: 0 0 12px; font-size: 1.35rem; }
    .tag {
      display: inline-block;
      padding: 6px 12px;
      border-radius: 6px;
      font-weight: 600;
      margin-bottom: 16px;
    }
    .http { background: #ffedd5; color: #9a3412; }
    .https { background: #dcfce7; color: #166534; }
    pre {
      background: #f5f5f4;
      border: 1px solid #d6d3d1;
      padding: 12px;
      border-radius: 6px;
      overflow-x: auto;
      font-size: 0.92rem;
    }
    a {
      display: inline-flex;
      align-items: center;
      min-height: 44px;
      padding: 10px 16px;
      margin-top: 12px;
      border-radius: 6px;
      background: #1d4ed8;
      color: #ffffff;
      text-decoration: none;
      font-weight: 600;
    }
    a:hover { background: #1e40af; }
    a:focus-visible { outline: 3px solid #1d4ed8; outline-offset: 2px; }
  </style>
</head>
<body>
  <main>
    <h1>Request Diterima oleh Server Apache</h1>
    <div class="tag ${STATUS_CLASS}">Protokol: ${PROTO} | Port: ${PORT}</div>
    <p><strong>IP Client:</strong> ${CLIENT_IP}</p>
    <p><strong>Body POST yang diterima server:</strong></p>
    <pre>${SAFE_BODY}</pre>
    <p>Cek di Wireshark: pada port 80 teks di atas muncul persis seperti ini di HTTP/TCP Stream, sedangkan pada port 443 hanya muncul paket TLS terenkripsi.</p>
    <a href="/">Kembali ke Halaman Uji</a>
  </main>
</body>
</html>
EOF
