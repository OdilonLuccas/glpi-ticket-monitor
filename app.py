from __future__ import annotations

import json
import queue
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from urllib.parse import urlencode

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
EXAMPLE_CONFIG_PATH = ROOT / "config.example.json"


def read_json(path: Path, fallback):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback


def queue_url(base_url: str, group_id: int) -> str:
    # GLPI criteria: (status Novo OR Em atendimento) AND grupo tecnico.
    pairs = [
        ("reset", "reset"),
        ("criteria[0][link]", "AND"),
        ("criteria[0][criteria][0][link]", "AND"),
        ("criteria[0][criteria][0][field]", "12"),
        ("criteria[0][criteria][0][searchtype]", "equals"),
        ("criteria[0][criteria][0][value]", "1"),
        ("criteria[0][criteria][1][link]", "OR"),
        ("criteria[0][criteria][1][field]", "12"),
        ("criteria[0][criteria][1][searchtype]", "equals"),
        ("criteria[0][criteria][1][value]", "2"),
        ("criteria[1][link]", "AND"),
        ("criteria[1][field]", "8"),
        ("criteria[1][searchtype]", "equals"),
        ("criteria[1][value]", str(group_id)),
    ]
    return f"{base_url.rstrip('/')}/front/ticket.php?{urlencode(pairs)}"


class GlpiMonitor:
    def __init__(self, config, events: queue.Queue):
        self.config = config
        self.events = events
        self.stop_flag = threading.Event()
        self.state_path = ROOT / config.get("state_file", "estado.json")
        self.state = read_json(self.state_path, {"baseline_ready": False, "tickets": {}})

    def emit(self, kind, data=None):
        self.events.put((kind, data))

    def save_state(self):
        self.state_path.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")

    def row_data(self, page):
        page.goto(queue_url(self.config["base_url"], int(self.config["group_id"])), wait_until="domcontentloaded")
        page.locator("table.search-results").wait_for(timeout=30000)
        if page.locator("table.search-results tbody tr").count() == 0:
            return []
        return page.locator("table.search-results tbody tr").evaluate_all("""rows => rows.map(row => {
          const cells = [...row.querySelectorAll('td')];
          const headers = [...(row.closest('table').querySelectorAll('thead th'))].map(x => x.innerText.trim().toUpperCase());
          const get = (needle) => { const i = headers.findIndex(h => h.includes(needle)); return i >= 0 ? (cells[i]?.innerText || '').trim() : ''; };
          const link = row.querySelector('a[href*="ticket.form.php?id="]');
          const id = link?.href.match(/[?&]id=(\\d+)/)?.[1] || '';
          return {id, title: link?.innerText.trim() || '', href: link?.href || '', status: get('STATUS'), group: get('GRUPO TÉCNICO'), tech: get('TÉCNICO')};
        }).filter(x => x.id)""")

    def process_ticket(self, page, ticket):
        record = self.state["tickets"].setdefault(ticket["id"], {"ticket": ticket, "collected": False, "followup": False})
        record["ticket"] = ticket
        page.goto(ticket["href"], wait_until="domcontentloaded")
        page.locator("body").wait_for()

        # Add the logged-in user as technician only when not already assigned.
        assign_select = page.locator('select[data-actor-type="assign"]')
        assigned = " ".join(assign_select.locator("option").all_text_contents()) if assign_select.count() else ""
        if self.config["current_user_name"].casefold() not in assigned.casefold():
            addme = page.locator('form[id^="addme_as_assign"]')
            if addme.count() == 0:
                raise RuntimeError("O GLPI não exibiu a ação para adicionar você como executor.")
            button = addme.locator('button[type="submit"], input[type="submit"]')
            if button.count():
                button.first.click()
            else:
                addme.evaluate("f => f.requestSubmit()")
            try:
                page.wait_for_load_state("domcontentloaded", timeout=10000)
            except PlaywrightTimeoutError:
                pass
            record["collected"] = True
            self.save_state()

        # Apply the named GLPI follow-up template when available; otherwise use the
        # editable text from config.json. The follow-up is public by GLPI default.
        if not record.get("followup"):
            follow_form = page.locator('form[action*="itilfollowup.form.php"]')
            if follow_form.count() == 0:
                raise RuntimeError("Formulário de acompanhamento não encontrado no chamado.")
            content = follow_form.locator('textarea[name="content"]')
            if not content.is_visible():
                page.get_by_text("Acompanhamentos", exact=True).first.click()
                content.wait_for(state="visible", timeout=10000)
            template = follow_form.locator('select[name="itilfollowuptemplates_id"]')
            template_name = self.config.get("followup_template_name", "").strip()
            matched = False
            if template.count() and template_name:
                options = template.locator("option").all()
                for option in options:
                    if option.inner_text().strip().casefold() == template_name.casefold():
                        template.select_option(value=option.get_attribute("value"))
                        matched = True
                        break
            if not matched:
                text = self.config.get("followup_text", "").strip()
                if not text:
                    raise RuntimeError("Configure followup_text em config.json.")
                content.fill(text)
            follow_form.locator('button[name="add"]').click()
            try:
                page.wait_for_load_state("domcontentloaded", timeout=10000)
            except PlaywrightTimeoutError:
                pass
            page.wait_for_timeout(500)
            record["followup"] = True
            self.save_state()

        record["collected"] = True
        record["ticket"] = ticket
        self.save_state()
        self.emit("ticket", record)

    def run(self):
        profile = ROOT / self.config.get("profile_dir", "perfil_glpi")
        self.emit("status", "Abrindo navegador. Entre no GLPI se solicitado.")
        try:
            with sync_playwright() as p:
                context = p.chromium.launch_persistent_context(str(profile), headless=False)
                page = context.pages[0] if context.pages else context.new_page()
                page.goto(self.config["base_url"], wait_until="domcontentloaded")
                self.emit("status", "Navegador aberto. Faça login no GLPI; a coleta começa assim que a fila carregar.")
                while not self.stop_flag.is_set():
                    try:
                        rows = self.row_data(page)
                        ids = {item["id"] for item in rows}
                        if not self.state.get("baseline_ready"):
                            for item in rows:
                                self.state["tickets"].setdefault(item["id"], {"ticket": item, "collected": False, "followup": False, "baseline": True})
                            self.state["baseline_ready"] = True
                            self.save_state()
                            self.emit("baseline", rows)
                        else:
                            for item in reversed(rows):
                                if item["id"] not in self.state["tickets"]:
                                    self.state["tickets"][item["id"]] = {"ticket": item, "collected": False, "followup": False, "new": True}
                                    self.save_state()
                                    self.emit("new", item)
                                record = self.state["tickets"].get(item["id"], {})
                                if record.get("new") and (not record.get("collected") or not record.get("followup")):
                                    try:
                                        self.process_ticket(page, item)
                                    except Exception as exc:
                                        record["error"] = str(exc)
                                        self.save_state()
                                        self.emit("error", {"ticket": item, "message": str(exc)})
                        self.emit("refresh", rows)
                    except PlaywrightTimeoutError:
                        self.emit("status", "A fila não carregou. Verifique o login e mantenha o navegador aberto.")
                    except Exception as exc:
                        self.emit("status", f"Erro de leitura: {exc}")
                    self.stop_flag.wait(max(10, int(self.config.get("interval_seconds", 60))))
                context.close()
        except Exception as exc:
            self.emit("status", f"Falha ao iniciar: {exc}")
        self.emit("stopped", None)

    def stop(self):
        self.stop_flag.set()


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("GLPI • Monitor de chamados Nível 1")
        self.root.geometry("1050x580")
        try:
            self.root.attributes("-topmost", True)
        except tk.TclError:
            # Alguns compositores/gerenciadores de janela Linux não expõem topmost.
            pass
        self.events = queue.Queue()
        self.monitor = None
        self.worker = None
        self.config = read_json(CONFIG_PATH, read_json(EXAMPLE_CONFIG_PATH, {}))
        self.status = tk.StringVar(value="Parado")
        self.build()
        self.root.after(250, self.consume_events)
        self.load_existing()

    def build(self):
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill="x")
        ttk.Label(top, text="Chamados Nível 1 coletados", font=("Segoe UI", 16, "bold")).pack(side="left")
        ttk.Button(top, text="Iniciar monitoramento", command=self.start).pack(side="right", padx=4)
        ttk.Button(top, text="Parar", command=self.stop).pack(side="right", padx=4)
        ttk.Label(self.root, textvariable=self.status, padding=(12, 0, 12, 8)).pack(fill="x")
        frame = ttk.Frame(self.root, padding=(12, 0, 12, 12))
        frame.pack(fill="both", expand=True)
        cols = ("id", "title", "status", "collected", "followup", "state")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings")
        for col, label, width in [("id", "Chamado", 80), ("title", "Título", 430), ("status", "Status", 180), ("collected", "Executor", 120), ("followup", "Acompanhamento", 120), ("state", "Situação", 180)]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        scroll.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<Double-1>", self.open_selected)
        ttk.Label(self.root, text="Dê duplo clique em um chamado para abri-lo no GLPI. A lista fica visível nesta janela.", padding=(12, 0, 12, 12)).pack(anchor="w")
        ttk.Label(self.root, text="Odilon.Oliveira • desenvolvido com assistência de IA", padding=(12, 0, 12, 8), foreground="#666666").pack(anchor="w")

    def upsert(self, record):
        item = record.get("ticket", {})
        tid = str(item.get("id", ""))
        if not tid:
            return
        state = record.get("error") or ("Coletado" if record.get("collected") and record.get("followup") else "Pendente")
        values = ("#" + tid, item.get("title", ""), item.get("status", ""), "Sim" if record.get("collected") else "Pendente", "Aplicado" if record.get("followup") else "Pendente", state)
        if self.tree.exists(tid):
            self.tree.item(tid, values=values)
        else:
            self.tree.insert("", "end", iid=tid, values=values)

    def load_existing(self):
        state = read_json(ROOT / self.config.get("state_file", "estado.json"), {"tickets": {}})
        for rec in state.get("tickets", {}).values():
            if rec.get("collected") or rec.get("new"):
                self.upsert(rec)

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        missing = []
        if not self.config.get("base_url") or "sua-organizacao" in self.config.get("base_url", ""):
            missing.append("base_url")
        if int(self.config.get("group_id", 0) or 0) <= 0:
            missing.append("group_id")
        if int(self.config.get("current_user_id", 0) or 0) <= 0 or self.config.get("current_user_name") == "Seu Nome":
            missing.append("current_user_name/current_user_id")
        if not self.config.get("followup_template_name", "").strip() and not self.config.get("followup_text", "").strip():
            missing.append("followup_template_name/followup_text")
        if missing:
            messagebox.showerror("Configuração incompleta", "Edite config.json antes de iniciar:\n\n" + "\n".join(missing))
            self.status.set("Configure os valores em config.json")
            return
        self.monitor = GlpiMonitor(self.config, self.events)
        self.worker = threading.Thread(target=self.monitor.run, daemon=True)
        self.worker.start()
        self.status.set("Inicializando...")

    def stop(self):
        if self.monitor:
            self.monitor.stop()
        self.status.set("Parando monitoramento...")

    def open_selected(self, _event=None):
        selected = self.tree.selection()
        if selected:
            tid = selected[0]
            import webbrowser
            webbrowser.open(f"{self.config['base_url']}/front/ticket.form.php?id={tid}")

    def consume_events(self):
        try:
            while True:
                kind, data = self.events.get_nowait()
                if kind == "status":
                    self.status.set(data)
                elif kind == "new":
                    self.upsert({"ticket": data, "new": True})
                elif kind == "ticket":
                    self.upsert(data)
                    self.root.bell()
                    item = data["ticket"]
                    self.root.after(0, lambda t=item: messagebox.showinfo("Chamado coletado", f"Chamado #{t['id']} — {t['title']}\nVocê foi adicionado como executor e o acompanhamento foi registrado. Faça a classificação do chamado."))
                elif kind == "error":
                    rec = {"ticket": data["ticket"], "new": True, "error": data["message"]}
                    self.upsert(rec)
                    self.root.bell()
                    messagebox.showwarning("Ação pendente no GLPI", f"Chamado #{data['ticket']['id']}: {data['message']}")
                elif kind == "refresh":
                    for item in data:
                        rec = read_json(self.monitor.state_path, {"tickets": {}}).get("tickets", {}).get(item["id"])
                        if rec and (rec.get("collected") or rec.get("new")):
                            self.upsert(rec)
                elif kind == "stopped":
                    self.status.set("Monitoramento parado")
        except queue.Empty:
            pass
        self.root.after(250, self.consume_events)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
