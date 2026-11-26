// Copy this file to secrets.h (gitignored) and fill it in. Never commit secrets.h.
#pragma once

// 2.4 GHz network: the ESP32-C6 can't join 5 GHz. If the name or password contains a " or a \, put a \ before it.
#define WIFI_SSID      "your-wifi-name"
#define WIFI_PASSWORD  "your-wifi-password"

// Where DORA asks how angry to be: your server ("https://<its address>/mood"; server/install.sh prints the
// three values below), or tools/test_server.py on your computer (plain http: only at home).
#define ANGER_URL      "http://192.168.1.10:8787/mood"
// Shared secret, sent as "Authorization: Bearer <token>". Any long row of letters and digits.
#define ANGER_TOKEN    "changeMeToManyLettersAndDigits"
// The server's self-signed certificate (/etc/dora/cert.pem, newlines as \n). Leave it out for plain http.
// #define ANGER_CERT  "-----BEGIN CERTIFICATE-----\n...\n-----END CERTIFICATE-----\n"
