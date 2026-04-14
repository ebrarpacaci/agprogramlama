CROWD_DETECTOR_HOST = "127.0.0.1"
CROWD_DETECTOR_PORT = 5001

CONTROL_CENTER_HOST = "127.0.0.1"
CONTROL_CENTER_PORT = 5002

METROBUS_HOST = "127.0.0.1"
METROBUS_PORT = 5003

STATIONS = [
    "Söğütlüçeşme",
    "Altunizade",
    "Acıbadem",
    "Uzunçayır",
    "Bostancı",
    "Kozyatağı",
    "Küçükyalı",
    "Maltepe",
    "Pendik",
]

CROWD_LEVELS = {
    "DÜŞÜK": (0, 30),
    "ORTA": (31, 70),
    "YÜKSEK": (71, 100),
    "KRİTİK": (101, 200),
}

# YÜKSEK ve KRİTİK için araç gönder
DISPATCH_THRESHOLD = 71

NVR_SEND_INTERVAL = 3
SOCKET_BUFFER_SIZE = 4096
MISSION_RETURN_TIME = 10
