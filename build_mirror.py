#!/usr/bin/env python3
# РАЗРЯД — публичное статическое зеркало. Без ИИ, детерминированно.
# Источник: https://shum24.spru.run/public/feed.json?hours=48 (+ /stats, /stats/channel)
# Вывод: index.html (без JS), feed.json, feed.txt, feed.md, rss.xml, llms.txt, status.json,
#        updates.json / updates.log (журнал фактической периодичности обновления).
import datetime, json, os, sys, urllib.request
APP = os.environ.get("SHUM24_APP", "https://shum24.spru.run")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
CH = "https://t.me/razryad_news"
UA = "Mozilla/5.0 (compatible; Shum24Mirror/2.0)"


def get(p):
    try:
        r = urllib.request.Request(APP + p, headers={"User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(r, timeout=40) as f:
            return json.loads(f.read().decode("utf-8", "replace"))
    except Exception:
        return {}


def msk():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)).strftime("%d.%m.%Y %H:%M")


def esc(s):
    s = "" if s is None else str(s)
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")


def plain(b):
    return "\n\n".join(s.strip() for s in str(b or "").split("\n")
                       if s.strip() and not s.strip().startswith("⚡ РАЗРЯД") and not s.strip().startswith("🖼"))


def rfc(ts):
    try:
        return datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00")).strftime("%a, %d %b %Y %H:%M:%S +0000")
    except Exception:
        return ""


def main():
    os.makedirs(OUT, exist_ok=True)
    feed, stats, chan = get("/public/feed.json?hours=48"), get("/stats"), get("/stats/channel")
    now = msk()
    posts = []
    for p in feed.get("posts") or []:
        q = dict(p)
        q["text"] = plain(p.get("body"))
        rel = p.get("relevance") or ""
        ed = str(p.get("editorial_mode") or "").startswith("editorial")
        q["type"] = "own_editorial" if ed else "direct_source"
        q["type_ru"] = "собственный редакционный материал" if ed else "новость по прямому источнику"
        q["independent_sources"] = len(p.get("sources") or [])
        q["media"] = {"url": p.get("photo_url") or p.get("video_url") or "",
                      "kind": "video" if p.get("video_url") else "photo", "origin": p.get("source_name") or "",
                      "relevance": rel,
                      "license_basis": {"event": "фото с места события", "stock": "стоковое фото",
                                        "generated": "сгенерированная иллюстрация"}.get(rel, rel or "не указано")}
        posts.append(q)
    n = len(posts)
    edl = [p for p in posts if p["type"] == "own_editorial"]
    wm = [p for p in posts if p["media"]["url"]]
    edp = round(100.0 * len(edl) / n, 1) if n else 0.0
    visp = round(100.0 * len(wm) / n, 1) if n else 0.0
    mc30 = (stats.get("media_class_last30") or {}).get("by_class") or {}
    aud = {"subscribers": chan.get("subscribers"),
           "views_24h": (chan.get("views_24h") or {}).get("total"), "reactions": chan.get("reactions")}
    metrics = {"updated_at_msk": now, "window_hours": 48, "posts_total": n, "posts_editorial": len(edl),
               "posts_direct": n - len(edl), "editorial_share_pct": edp, "editorial_target_pct": 70,
               "visual_coverage_pct": visp,
               "media_class_last10": (stats.get("media_class_last10") or {}).get("by_class") or {},
               "media_class_last30": mc30, "real_event_photo_last30": mc30.get("real_event_photo"), "audience": aud,
               "note": "Финансовая статистика и внутренняя техника (лимиты, расходы, состояние сбора, очередь, резерв, ошибки, дефекты) передаются владельцу по защищённому каналу."}
    w = lambda fn, d: open(os.path.join(OUT, fn), "w", encoding="utf-8").write(d)
    w("feed.json", json.dumps({"ok": True, "channel": feed.get("channel", "РАЗРЯД"),
                               "channel_url": feed.get("channel_url", CH), "updated_at": now, "window_hours": 48,
                               "count": n, "metrics": metrics, "posts": posts}, ensure_ascii=False, indent=1))
    w("status.json", json.dumps({"ok": True, "updated_at_msk": now, "metrics": metrics}, ensure_ascii=False, indent=1))

    def head(p):
        return "%s МСК · %s · %s · рубрика: %s · независимых подтверждений: %d" % (
            p.get("published_at_msk"), p.get("source_name"), p["type_ru"], p.get("category"), p["independent_sources"])

    T = ["РАЗРЯД — новостная лента (последние 48 часов)", "Обновлено: %s МСК" % now, "Канал: %s" % CH, "", "--- СВОДКА ---",
         "Публикаций: %d | своих редакционных: %d (%s%%, цель 70%%) | прямых источников: %d | с изображением: %d (%s%%)"
         % (n, len(edl), edp, n - len(edl), len(wm), visp),
         "Реальных кадров событий за последние 30 публикаций: %s" % metrics["real_event_photo_last30"],
         "Аудитория: подписчиков %s, просмотров за 24 ч %s, реакций %s" % (aud["subscribers"], aud["views_24h"], aud["reactions"]),
         "Финансовая статистика и внутренняя техника — по защищённому каналу.", "", "--- ПУБЛИКАЦИИ ---"]
    for p in posts:
        T += ["", "[%s] %s" % (p.get("published_at_msk"), p.get("headline")), head(p)]
        if p.get("source_url"):
            T.append("Первоисточник: %s" % p["source_url"])
        T.append("Telegram: %s" % p.get("telegram_link"))
        if p["media"]["url"]:
            T.append("Изображение: %s (%s; происхождение: %s; права: %s)" % (
                p["media"]["url"], p["media"]["kind"], p["media"]["origin"], p["media"]["license_basis"]))
        T += ["", p["text"]]
    w("feed.txt", "\n".join(T) + "\n")

    M = ["# РАЗРЯД — новостная лента", "", "Обновлено: **%s МСК** · канал: %s · окно 48 часов" % (now, CH), "",
         "| Показатель | Значение |", "|---|---|", "| Публикаций за 48 ч | %d |" % n,
         "| Своих редакционных | %d (%s%%, цель 70%%) |" % (len(edl), edp), "| Прямых источников | %d |" % (n - len(edl)),
         "| Покрытие изображениями | %s%% |" % visp,
         "| Реальные кадры событий (последние 30) | %s |" % metrics["real_event_photo_last30"],
         "| Подписчиков | %s |" % aud["subscribers"], "| Просмотров за 24 ч | %s |" % aud["views_24h"],
         "| Реакций | %s |" % aud["reactions"], "| Финансы и внутренняя техника | по защищённому каналу |", "", "---", ""]
    for p in posts:
        M += ["### %s" % p.get("headline"), "", "*%s*" % head(p), ""]
        lk = []
        if p.get("telegram_link"):
            lk.append("[Telegram](%s)" % p["telegram_link"])
        if p.get("source_url"):
            lk.append("[первоисточник](%s)" % p["source_url"])
        if lk:
            M += [" · ".join(lk), ""]
        if p["media"]["url"]:
            M += ["![%s](%s)" % (p.get("headline"), p["media"]["url"]), ""]
        M += [p["text"], ""]
    w("feed.md", "\n".join(M) + "\n")

    it = ["<item><title>%s</title><link>%s</link><guid isPermaLink=\"false\">shum24-%s</guid><pubDate>%s</pubDate>"
          "<category>%s</category><description><![CDATA[%s]]></description><source url=\"%s\">%s</source></item>"
          % (esc(p.get("headline")), esc(p.get("telegram_link")), p.get("id"), rfc(p.get("published_at", "")),
             esc(p.get("category")), esc(p["text"]), esc(p.get("source_url", "")), esc(p.get("source_name"))) for p in posts]
    w("rss.xml", "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<rss version=\"2.0\"><channel><title>РАЗРЯД</title>"
                "<link>%s</link><description>Новостной канал РАЗРЯД. Обновлено %s МСК.</description><lastBuildDate>%s</lastBuildDate>%s"
                "</channel></rss>" % (CH, esc(now), rfc(datetime.datetime.now(datetime.timezone.utc).isoformat()), "".join(it)))

    w("llms.txt", "\n".join([
        "# РАЗРЯД — новостной канал", "",
        "> Русскоязычный новостной канал. Полные тексты публикаций за последние 48 часов,",
        "> время по МСК, первоисточники, тип материала, изображения и факты качества.", "",
        "Обновлено: %s МСК" % now, "",
        "## Форматы (без JavaScript, без авторизации, без токенов и cookies)",
        "- JSON: /feed.json", "- TXT: /feed.txt", "- Markdown: /feed.md", "- RSS: /rss.xml",
        "- HTML: /index.html", "- Только метрики: /status.json", "- Периодичность: /updates.json",
        "- Telegram: https://t.me/s/razryad_news",
        "- Источник данных: %s/public/feed.json?hours=48" % APP, "",
        "## Поля", "- posts[]: headline, text (полный текст), published_at_msk, source_name, source_url,",
        "  telegram_link, category, type (own_editorial | direct_source), independent_sources,",
        "  media {url, kind, origin, relevance, license_basis}",
        "- metrics: posts_total, posts_editorial, editorial_share_pct (цель 70), visual_coverage_pct,",
        "  media_class_last10/30, real_event_photo_last30, audience", "",
        "## Правила канала", "- Один Telegram-пост — одно событие.",
        "- Собственный редакционный материал требует двух независимых первоисточников.",
        "- Публикация каждые 15 минут, до 96 постов в сутки.", "",
        "Финансовая статистика и внутренняя техника публично не публикуются."]) + "\n")

    rows = []
    for p in posts:
        img = '<img src="%s" alt="%s" loading="lazy">' % (esc(p["media"]["url"]), esc(p.get("headline"))) if p["media"]["url"] else ""
        sr = ' · <a href="%s">источник</a>' % esc(p["source_url"]) if p.get("source_url") else ""
        lic = ('<p class=lic>Изображение: %s (%s; происхождение: %s; права: %s)</p>'
               % (esc(p["media"]["url"]), esc(p["media"]["kind"]), esc(p["media"]["origin"]), esc(p["media"]["license_basis"]))) if p["media"]["url"] else ""
        rows.append("<article class=post><h2>%s</h2><p class=meta>%s · <a href=\"%s\">Telegram</a>%s</p>%s"
                    "<p class=src>Первоисточник: <a href=\"%s\">%s</a></p><p class=text>%s</p>%s</article>"
                    % (esc(p.get("headline")), esc(head(p)), esc(p.get("telegram_link")), sr, img,
                       esc(p.get("source_url", "")), esc(p.get("source_name")), esc(p["text"]).replace("\n", "<br>"), lic))
    css = ("body{font:16px/1.55 -apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;background:#f5f6f8;color:#12161c}"
           ".wrap{max-width:880px;margin:0 auto;padding:20px 16px 60px}h1{font-size:24px;margin:0 0 4px}"
           ".upd{color:#3f4756;font-size:14px;margin:0 0 14px}.cards{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 18px}"
           ".card{background:#fff;border:1px solid #e2e5ea;border-radius:8px;padding:8px 10px;font-size:13px}"
           ".card b{display:block;font-size:16px}table{border-collapse:collapse;width:100%;background:#fff;font-size:14px}"
           "td,th{border:1px solid #e2e5ea;padding:6px 8px;text-align:left}"
           ".post{background:#fff;border:1px solid #e2e5ea;border-radius:10px;padding:14px 16px;margin:0 0 14px}"
           ".post h2{font-size:19px;margin:0 0 6px}.meta{color:#3f4756;font-size:13px;margin:0 0 8px}"
           ".src{font-size:13px;margin:0 0 8px}.text{margin:0 0 8px}.lic{font-size:12px;color:#6b7280;margin:0}"
           "img{max-width:100%;border-radius:6px;margin:0 0 8px}a{color:#1c5fd6}footer{color:#6b7280;font-size:13px;margin-top:24px}")
    html = ("<!doctype html>\n<html lang=\"ru\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta http-equiv=\"refresh\" content=\"300\">"
            "<title>РАЗРЯД — публичная лента новостей</title>"
            "<meta name=\"description\" content=\"Публикации канала РАЗРЯД за последние 48 часов: полные тексты, время по МСК, первоисточники, ссылки на Telegram, факты качества.\">"
            "<link rel=\"icon\" href=\"favicon.svg\"><style>" + css + "</style></head><body><div class=wrap>"
            "<h1>РАЗРЯД — новостной канал</h1><p class=upd>Обновлено: <b>" + esc(now) + " МСК</b> · канал: <a href=\""
            + esc(CH) + "\">t.me/razryad_news</a> · окно 48 часов · статический снимок, без JavaScript</p>"
            "<div class=cards><div class=card><b>" + str(n) + "</b>публикаций</div><div class=card><b>" + str(len(edl))
            + "</b>своих материалов (" + str(edp) + "%, цель 70%)</div><div class=card><b>" + str(visp)
            + "%</b>с изображением</div><div class=card><b>" + str(metrics["real_event_photo_last30"])
            + "</b>реальных кадров событий (30 последних)</div><div class=card><b>" + str(aud["subscribers"])
            + "</b>подписчиков</div></div><h2>Факты качества продукта</h2><table><tr><th>Показатель</th><th>Значение</th></tr>"
            "<tr><td>Публикаций в окне 48 ч</td><td>" + str(n) + " (интервал 15 мин, до 96 постов в сутки)</td></tr>"
            "<tr><td>Тип материала</td><td>" + str(len(edl)) + " своих редакционных из " + str(n) + " (цель 70%), "
            + str(n - len(edl)) + " по прямому источнику</td></tr><tr><td>Покрытие изображениями</td><td>" + str(visp)
            + "%</td></tr><tr><td>Реальные кадры событий</td><td>" + str(metrics["real_event_photo_last30"])
            + " за последние 30 публикаций</td></tr><tr><td>Аудитория</td><td>подписчиков " + str(aud["subscribers"])
            + ", просмотров за 24 ч " + str(aud["views_24h"]) + ", реакций " + str(aud["reactions"])
            + "</td></tr><tr><td>Финансы и техника</td><td>передаются по защищённому каналу, публично не выкладываются</td></tr>"
            "</table><h2>Публикации</h2>\n" + "\n".join(rows)
            + "\n<footer>Без JavaScript: <a href=\"feed.json\">feed.json</a> · <a href=\"feed.txt\">feed.txt</a>"
            " · <a href=\"feed.md\">feed.md</a> · <a href=\"rss.xml\">rss.xml</a> · <a href=\"llms.txt\">llms.txt</a>"
            " · <a href=\"status.json\">status.json</a> · <a href=\"updates.json\">updates.json</a></footer></div></body></html>")
    w("index.html", html)

    try:
        with open(os.path.join(OUT, "updates.log"), "a", encoding="utf-8") as f:
            f.write("%s | posts=%d | build_ok\n" % (now, n))
        lines = [l for l in open(os.path.join(OUT, "updates.log"), encoding="utf-8").read().splitlines() if l.strip()][-200:]
        w("updates.json", json.dumps({"ok": True, "runs": len(lines), "last_run_msk": now, "interval_target_minutes": 5,
                                      "runs_log": lines[-60:]}, ensure_ascii=False, indent=1))
    except Exception as e:
        print("updates log error:", e)
    print("mirror built: %d posts, %s MSK, editorial %d/%d, real event photos (last30): %s"
          % (n, now, len(edl), n, metrics["real_event_photo_last30"]))


if __name__ == "__main__":
    main()
