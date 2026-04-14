from __future__ import annotations

import datetime
import random
import socket
import threading
import time
from typing import List

from config import METROBUS_HOST, METROBUS_PORT
from socket_utils import recv_json, send_json


class Metrobus:
    def __init__(self) -> None:
        self.host = METROBUS_HOST
        self.port = METROBUS_PORT
        self.dispatch_log: List[str] = []
        self.log_lock = threading.Lock()

    @staticmethod
    def get_timestamp() -> str:
        return datetime.datetime.now().strftime("%H:%M:%S")

    def add_log(self, message: str) -> None:
        entry = f"[{self.get_timestamp()}] {message}"
        print(f"\n  {entry}")
        with self.log_lock:
            self.dispatch_log.append(entry)

    def simulate_trip(self, bus_id: str, destination: str, crowd_count: int, crowd_level: str) -> None:
        travel_time = random.randint(3, 7)
        step_delay = max(1, travel_time // 3)

        self.add_log(f"🚦 {bus_id} hareket etti → {destination}")
        time.sleep(step_delay)
        self.add_log(f"🛣️ {bus_id} yolda...")
        time.sleep(step_delay)
        self.add_log(f"🚏 {bus_id} durağa yaklaşıyor → {destination}")
        time.sleep(step_delay)
        self.add_log(
            f"✅ {bus_id} VARIŞ: {destination} ({crowd_count} yolcu / Seviye: {crowd_level})"
        )
        time.sleep(random.randint(2, 4))
        self.add_log(f"🚌 {bus_id} {destination} durağından yolcularla ayrıldı.")

    def handle_command(self, conn: socket.socket, addr) -> None:
        with conn:
            try:
                message = recv_json(conn)
                command = str(message.get("command", ""))
                bus_id = str(message.get("bus_id", "?"))
                destination = str(message.get("destination", "?"))
                crowd_count = int(message.get("crowd_count", 0))
                crowd_level = str(message.get("crowd_level", "?"))
                timestamp = str(message.get("timestamp", "?"))

                print(f"\n{'─'*60}")
                print(f"  [{self.get_timestamp()}] 📨 KOMUT ALINDI")
                print(f"  Komut     : {command}")
                print(f"  Araç      : {bus_id}")
                print(f"  Hedef     : {destination}")
                print(f"  Kalabalık : {crowd_count} kişi [{crowd_level}]")
                print(f"  Merkez TS : {timestamp}")

                if command != "DISPATCH":
                    send_json(conn, {"status": "ERROR", "message": "Bilinmeyen komut"})
                    return

                send_json(conn, {"status": "OK", "message": f"{bus_id} göreve çıkıyor"})
                threading.Thread(
                    target=self.simulate_trip,
                    args=(bus_id, destination, crowd_count, crowd_level),
                    daemon=True,
                ).start()
            except Exception as exc:
                send_json(conn, {"status": "ERROR", "message": str(exc)})

    def print_log_periodically(self) -> None:
        while True:
            time.sleep(30)
            with self.log_lock:
                if self.dispatch_log:
                    print(f"\n{'='*60}")
                    print(f"  📋 GÖREV GEÇMİŞİ (son {min(10, len(self.dispatch_log))} kayıt)")
                    for entry in self.dispatch_log[-10:]:
                        print(f"  {entry}")
                    print(f"{'='*60}\n")

    def run(self) -> None:
        print("=" * 60)
        print("  🚌 METROBÜS ARAÇ SERVİSİ BAŞLADI")
        print(f"  Dinleniyor : {self.host}:{self.port}")
        print("=" * 60)
        print("\n  Komut bekleniyor...\n")

        threading.Thread(target=self.print_log_periodically, daemon=True).start()

        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(20)

        while True:
            conn, addr = server.accept()
            threading.Thread(target=self.handle_command, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    Metrobus().run()
