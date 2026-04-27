import customtkinter as ctk
import tkinter as tk
from threading import Thread
import time
import sys
import os

# Import our IPC modules
from core.hybrid_ipc import HybridIPC
from utils.performance import PerformanceMonitor
from utils.visualizer import LiveChart
import datetime
import multiprocessing

class ChatApp(ctk.CTk):
    def __init__(self, process_name, ipc_obj: HybridIPC, registry):
        super().__init__()
        
        self.process_name = process_name
        self.ipc = ipc_obj
        self.registry = registry
        self.perf_monitor = PerformanceMonitor()
        
        # UI Setup
        self.title(f"IPC Chat System - {self.process_name}")
        self.geometry("800x650")
        ctk.set_appearance_mode("dark")
        
        self.create_widgets()
        
        # Start receive thread
        self.running = True
        self.receive_thread = Thread(target=self.receive_loop, daemon=True)
        self.receive_thread.start()

    def create_widgets(self):
        # Header
        self.header = ctk.CTkLabel(self, text=f"Logged in as: {self.process_name}", font=("Inter", 22, "bold"))
        self.header.pack(pady=10)
        
        # Method Selector Frame
        self.method_frame = ctk.CTkFrame(self)
        self.method_frame.pack(pady=5, fill="x", padx=10)
        
        self.method_label = ctk.CTkLabel(self.method_frame, text="Active IPC Method:", font=("Inter", 12))
        self.method_label.pack(side="left", padx=10)
        
        self.method_menu = ctk.CTkOptionMenu(
            self.method_frame, 
            values=["pipe", "queue", "shm", "adaptive"],
            command=self.change_method
        )
        self.method_menu.set("pipe")
        self.method_menu.pack(side="left", padx=10)

        self.clear_btn = ctk.CTkButton(self.method_frame, text="Clear Log", width=100, command=self.clear_log)
        self.clear_btn.pack(side="right", padx=10)
        
        self.export_btn = ctk.CTkButton(self.method_frame, text="Export Stats", width=100, command=self.export_stats)
        self.export_btn.pack(side="right", padx=10)

        # Main Content Area
        self.main_container = ctk.CTkFrame(self)
        self.main_container.pack(fill="both", expand=True)

        # Sidebar (User List)
        self.sidebar = ctk.CTkFrame(self.main_container, width=150)
        self.sidebar.pack(side="left", fill="y", padx=5, pady=5)
        
        self.sidebar_label = ctk.CTkLabel(self.sidebar, text="Online Users", font=("Inter", 14, "bold"))
        self.sidebar_label.pack(pady=10)
        
        self.user_list_text = ctk.CTkTextbox(self.sidebar, width=140, height=300)
        self.user_list_text.pack(padx=5, pady=5)
        self.user_list_text.configure(state="disabled")

        # Chat and Chart Area
        self.content_frame = ctk.CTkFrame(self.main_container)
        self.content_frame.pack(side="right", fill="both", expand=True)

        # Performance Visualization
        self.viz_frame = ctk.CTkFrame(self.content_frame)
        self.viz_frame.pack(pady=10, fill="both")
        self.chart = LiveChart(self.viz_frame, title="Throughput (msg/s)")
        self.chart.widget.pack(pady=5, padx=5, fill="both", expand=True)

        # Chat Log
        self.chat_log = ctk.CTkTextbox(self.content_frame, height=200, width=500)
        self.chat_log.pack(pady=10, padx=10, fill="both", expand=True)
        self.chat_log.configure(state="disabled")

        # Input Area
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.pack(pady=10, fill="x", padx=20)
        
        self.msg_entry = ctk.CTkEntry(self.input_frame, placeholder_text="Type a message...", width=300)
        self.msg_entry.pack(side="left", padx=5, pady=5, expand=True, fill="x")
        self.msg_entry.bind("<Return>", lambda e: self.send_message())

        self.recipient_menu = ctk.CTkOptionMenu(
            self.input_frame,
            values=["All"],
            width=100
        )
        self.recipient_menu.set("All")
        self.recipient_menu.pack(side="left", padx=5, pady=5)

        self.send_btn = ctk.CTkButton(self.input_frame, text="Send", command=self.send_message, width=80)
        self.send_btn.pack(side="right", padx=5, pady=5)

        # Performance Stats
        self.stats_label = ctk.CTkLabel(self, text="Throughput: 0 msg/s | Avg Latency: 0 ms", font=("Inter", 12))
        self.stats_label.pack(side="bottom", pady=10)

    def log(self, sender, message):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.chat_log.configure(state="normal")
        self.chat_log.insert("end", f"[{timestamp}] {sender}: {message}\n")
        self.chat_log.configure(state="disabled")
        self.chat_log.see("end")

    def change_method(self, method):
        if self.ipc:
            self.ipc.set_mode(method)
            self.log("SYSTEM", f"Switched to: {method}")

    def send_message(self):
        msg = self.msg_entry.get()
        recipient = self.recipient_menu.get()
        
        if msg and self.ipc:
            start_time = time.time()
            self.ipc.send(msg, recipient=recipient)
            latency = (time.time() - start_time) * 1000  # ms
            
            if recipient == "All":
                self.log("Me", msg)
            else:
                self.log(f"Me (to {recipient})", msg)
                
            self.msg_entry.delete(0, "end")
            self.perf_monitor.record_message(latency)
            self.update_stats()

    def receive_loop(self):
        # Initial user list refresh
        self.update_user_list()
        
        while self.running:
            if self.ipc:
                msg = self.ipc.receive()
                if msg:
                    # Message is already formatted as "User: Text" in multi-user
                    self.log_direct(msg)
                    self.perf_monitor.record_message(0) 
                    self.update_stats()
            
            # Refresh user list periodically (~ every 2 seconds)
            if int(time.time()) % 2 == 0:
                self.update_user_list()
                
            time.sleep(0.01)

    def log_direct(self, full_message):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.chat_log.configure(state="normal")
        self.chat_log.insert("end", f"[{timestamp}] {full_message}\n")
        self.chat_log.configure(state="disabled")
        self.chat_log.see("end")

    def update_user_list(self):
        try:
            if self.registry:
                users = self.registry.get_all_users()
                
                # Update text list
                self.user_list_text.configure(state="normal")
                self.user_list_text.delete("1.0", "end")
                for user in users:
                    self.user_list_text.insert("end", f"• {user}\n")
                self.user_list_text.configure(state="disabled")
                
                # Update Recipient Dropdown
                current_recipient = self.recipient_menu.get()
                available_recipients = ["All"] + [u for u in users if u != self.process_name]
                self.recipient_menu.configure(values=available_recipients)
                if current_recipient not in available_recipients:
                    self.recipient_menu.set("All")
        except:
            pass

    def clear_log(self):
        self.chat_log.configure(state="normal")
        self.chat_log.delete("1.0", "end")
        self.chat_log.configure(state="disabled")

    def export_stats(self):
        try:
            stats = self.perf_monitor.stop_measure()
            filename = f"stats_{self.process_name}_{int(time.time())}.csv"
            with open(filename, "w") as f:
                f.write("Metric,Value\n")
                for k, v in stats.items():
                    f.write(f"{k},{v}\n")
            self.log("SYSTEM", f"Stats exported to {filename}")
        except Exception as e:
            self.log("ERROR", f"Export failed: {str(e)}")

    def update_stats(self):
        # Start measure if not started
        if self.perf_monitor.start_time is None:
            self.perf_monitor.start_measure()
            
        stats = self.perf_monitor.stop_measure()
        self.stats_label.configure(
            text=f"Throughput: {stats['throughput']:.2f} msg/s | Avg Latency: {stats['avg_latency']:.2f} ms"
        )
        # Update Chart
        self.chart.update_data(stats['throughput'])
        
        # Restart measurement every 1 second for rolling average
        if stats['duration'] > 1.0:
            self.perf_monitor.start_measure()

    def on_closing(self):
        self.running = False
        if self.ipc:
            self.ipc.close()
        self.destroy()

if __name__ == "__main__":
    # This script is meant to be launched by a manager, but can be tested independently
    app = ChatApp("TestProcess")
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
