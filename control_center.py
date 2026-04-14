from __future__ import annotations

import datetime
import socket
import threading
import time
from typing import Dict, Optional

from config import (
    CONTROL_CENTER_HOST,
    CONTROL_CENTER_PORT,
    METROBUS_HOST,
    METROBUS_PORT,
    MISSION_RETURN_TIME,
    STATIONS,
)
from socket_utils import recv_json, send_json


class ControlCenter:
    def __init__(self) -> None:
        self.host = CONTROL_CENTER_HOST
        self.port = CONTROL_CENTER_PORT
        self.metrobus_host = METROBUS_HOST
        self.metrobus_port = METROBUS_PORT
        self.stations = STATIONS
        self.fleet: Dict[str, Dict[str, str]] = {
            "MB-01": {"status": "HAZIR", "location": "Söğütlüçeşme"},
            "MB-02": {"status": "HAZIR", "location": "Maltepe"},
            "MB-03": {"status": "HAZIR", "location": "Bostancı"},
            "MB-04": {"status": "HAZIR", "location": "Pendik"},
            "MB-05": {"status": "HAZIR", "location": "Altunizade"},
        }
        self.fleet_lock = threading.Lock()

    @staticmethod
    def get_timestamp() -> str:
        return datetime.datetime.now().strftime("%H:%M:%S")

    def print_fleet_status(self) -> None:
        print(f"\n  {'─'*20} Filo Durumu {'─'*20}")
        with self.fleet_lock:
            for bus_id, info in self.fleet.items():
                icon = "🟢" if info["status"] == "HAZIR" else "🚌"
                print(f"  {icon} {bus_id} │ {info['status']:<8} │ {info['location']}")

    def find_available_bus(self, target_station: str) -> Optional[str]:
        with self.fleet_lock:
            for bus_id, info in self.fleet.items():
                if info["status"] == "HAZIR" and info["location"] == target_station:
                    return bus_id
            for bus_id, info in self.fleet.items():
                if info["status"] == "HAZIR":
                    return bus_id
        return None

    def mark_bus_dispatched(self, bus_id: str, destination: str) -> None:
        with self.fleet_lock:
            self.fleet[bus_id]["status"] = "YOLDA"
            self.fleet[bus_id]["location"] = destination

    def mark_bus_returned(self, bus_id: str, station: str) -> None:
        with self.fleet_lock:
            self.fleet[bus_id]["status"] = "HAZIR"
            self.fleet[bus_id]["location"] = station

    def send_dispatch_command(self, bus_id: str, station: str, count: int, level: str) -> bool:
        payload = {
            "source": "CONTROL_CENTER",
            "timestamp": self.get_timestamp(),
            "command": "DISPATCH",
            "bus_id": bus_id,
            "destination": station,
            "crowd_count": count,
            "crowd_level": level,
        }

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.connect((self.metrobus_host, self.metrobus_port))
                send_json(sock, payload)
                ack = recv_json(sock)
                print(f"    [ACK] Metrobus → {ack.get('message', 'Yanıt yok')}")
                return ack.get("status") == "OK"
        except ConnectionRefusedError:
            print(
                f"    [HATA] Metrobus servisine bağlanılamadı "
                f"({self.metrobus_host}:{self.metrobus_port})."
            )
            return False

    def schedule_return(self, bus_id: str, station: str) -> None:
        def return_after_mission() -> None:
            time.sleep(MISSION_RETURN_TIME)
            self.mark_bus_returned(bus_id, station)
            print(
                f"\n  [{self.get_timestamp()}] ✅ {bus_id} görevi tamamladı "
                f"ve {station} durağında hazır duruma geçti."
            )

        threading.Thread(target=return_after_mission, daemon=True).start()

    def process_alert(self, station: str, info: Dict[str, int | str]) -> None:
        count = int(info["count"])
        level = str(info["level"])

        bus_id = self.find_available_bus(station)
        if not bus_id:
            print(f"    ⛔ {station} için müsait araç yok. Filo meşgul.")
            return

        print(f"    🚌 {bus_id} → {station} ({count} kişi / {level})")
        self.mark_bus_dispatched(bus_id, station)
        success = self.send_dispatch_command(bus_id, station, count, level)

        if success:
            self.schedule_return(bus_id, station)
        else:
            self.mark_bus_returned(bus_id, station)

    def handle_client(self, conn: socket.socket, addr) -> None:
        with conn:
            try:
                message = recv_json(conn)
                alerts = message.get("alerts", {})
                timestamp = message.get("timestamp", "?")
                if not isinstance(alerts, dict):
                    raise ValueError("Geçersiz alerts formatı")

                print(f"\n{'─'*60}")
                print(f"  [{self.get_timestamp()}] 🏢 MERKEZ – {len(alerts)} uyarı alındı")
                print(f"  Kaynak zaman damgası : {timestamp}")
                self.print_fleet_status()
                print("\n  ► Araç atama kararları:")

                for station, info in alerts.items():
                    threading.Thread(
                        target=self.process_alert,
                        args=(station, info),
                        daemon=True,
                    ).start()

                send_json(conn, {"status": "OK", "message": "Uyarılar işlendi"})
            except Exception as exc:
                send_json(conn, {"status": "ERROR", "message": str(exc)})

    def run(self) -> None:
        print("=" * 60)
        print("  🏢 MERKEZ KONTROL SİSTEMİ BAŞLADI")
        print(f"  Dinleniyor : {self.host}:{self.port}")
        print(f"  Toplam araç : {len(self.fleet)}")
        print("=" * 60)
        self.print_fleet_status()

        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(10)
        print("\n  Bağlantı bekleniyor...\n")

        while True:
            conn, addr = server.accept()
            threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    ControlCenter().run()
