"""Main Flask application for the Avito daily rental monitor."""

import json
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

import metro_stations
import scheduler
import scraper
import telegram_notifier

load_dotenv()

app = Flask(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

DEFAULT_CONFIG = {
    "metro_station": "",
    "walk_minutes": 15,
    "max_price": 0,
    "bot_token": "",
    "chat_id": "",
    "run_time": "09:00",
    "schedule_enabled": False,
}


def load_config() -> dict:
    """Load configuration from config.json with env-var fallbacks."""
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg.update(json.load(f))
        except (json.JSONDecodeError, OSError):
            pass
    if not cfg.get("bot_token"):
        cfg["bot_token"] = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not cfg.get("chat_id"):
        cfg["chat_id"] = os.environ.get("TELEGRAM_CHAT_ID", "")
    return cfg


def save_config(cfg: dict) -> None:
    """Persist configuration to config.json."""
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def run_scheduled_job() -> None:
    """Scheduled callback: search apartments and send a Telegram report."""
    print("[scheduler] Running scheduled job…")
    try:
        cfg = load_config()
        results = scraper.get_results_for_three_days(
            cfg["metro_station"], cfg["walk_minutes"], cfg["max_price"]
        )
        resp = telegram_notifier.send_report(
            cfg["bot_token"],
            cfg["chat_id"],
            cfg["metro_station"],
            cfg["walk_minutes"],
            cfg["max_price"],
            results,
        )
        print(f"[scheduler] Report sent: {resp}")
    except Exception as exc:
        print(f"[scheduler] Error: {exc}")


# --------------- Routes ---------------


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/search", methods=["POST"])
def api_search():
    try:
        data = request.get_json(force=True)
        results = scraper.get_results_for_three_days(
            data["metro_station"], int(data["walk_minutes"]), int(data["max_price"])
        )
        return jsonify({"ok": True, "results": results})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)})


@app.route("/api/save-settings", methods=["POST"])
def api_save_settings():
    try:
        data = request.get_json(force=True)
        cfg = load_config()
        cfg.update(data)
        save_config(cfg)

        if cfg.get("schedule_enabled") and cfg.get("run_time"):
            scheduler.start_schedule(cfg["run_time"], run_scheduled_job)
        else:
            scheduler.stop_schedule()

        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)})


@app.route("/api/test-telegram", methods=["POST"])
def api_test_telegram():
    try:
        data = request.get_json(force=True)
        result = telegram_notifier.test_connection(data["bot_token"], data["chat_id"])
        return jsonify(result)
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)})


@app.route("/api/send-report", methods=["POST"])
def api_send_report():
    try:
        cfg = load_config()
        results = scraper.get_results_for_three_days(
            cfg["metro_station"], cfg["walk_minutes"], cfg["max_price"]
        )
        resp = telegram_notifier.send_report(
            cfg["bot_token"],
            cfg["chat_id"],
            cfg["metro_station"],
            cfg["walk_minutes"],
            cfg["max_price"],
            results,
        )
        return jsonify(resp)
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)})


@app.route("/api/set-schedule", methods=["POST"])
def api_set_schedule():
    try:
        data = request.get_json(force=True)
        cfg = load_config()
        enabled = data.get("enabled", False)
        run_time = data.get("run_time", cfg.get("run_time", "09:00"))

        if enabled:
            result = scheduler.start_schedule(run_time, run_scheduled_job)
            if not result.get("ok"):
                return jsonify(result)
            cfg["schedule_enabled"] = True
            cfg["run_time"] = run_time
            save_config(cfg)
            return jsonify({"ok": True, "next_run": result.get("next_run")})
        else:
            scheduler.stop_schedule()
            cfg["schedule_enabled"] = False
            cfg["run_time"] = run_time
            save_config(cfg)
            return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)})


@app.route("/api/schedule-status")
def api_schedule_status():
    return jsonify(scheduler.get_status())


def _mask_token(token: str) -> str:
    """Mask all but the last 4 characters of a token."""
    if len(token) > 4:
        return "*" * (len(token) - 4) + token[-4:]
    return "*" * len(token)


@app.route("/api/get-settings")
def api_get_settings():
    cfg = load_config()
    cfg["bot_token"] = _mask_token(cfg.get("bot_token", ""))
    return jsonify(cfg)


@app.route("/api/metro-search")
def api_metro_search():
    q = request.args.get("q", "")
    results = metro_stations.search_stations(q)
    return jsonify({"results": results})


# --------------- Startup ---------------

if __name__ == "__main__":
    cfg = load_config()
    if cfg.get("schedule_enabled") and cfg.get("run_time"):
        scheduler.start_schedule(cfg["run_time"], run_scheduled_job)
    app.run(host="0.0.0.0", port=5001, debug=False)
