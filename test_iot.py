import requests

URL = "http://127.0.0.1:5000/api/sensor"

HEADERS = {
    "Content-Type": "application/json",
    "X-API-KEY": "gizli_anahtar",
}

data = {
    "temperature": 27.5,
    "water_level": 52,
    "smoke_level": 28,
    "door": "Kapalı",
}

response = requests.post(URL, json=data, headers=HEADERS)

print("Status code:", response.status_code)
print("Response body:", response.text)
