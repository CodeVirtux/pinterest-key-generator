import argparse
import re
import sys

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


def validate_pin_id(pin_id: str) -> str:
    value = (pin_id or "").strip()
    if not value.isdigit():
        raise ValueError("Pin ID must be numeric.")
    return value


def clean_unique(values):
    out = []
    seen = set()
    for value in values:
        text = re.sub(r"\s+", " ", str(value)).strip()
        if not text:
            continue
        low = text.lower()
        if low in seen:
            continue
        seen.add(low)
        out.append(text)
    return out


def extract_exact_pin_keywords(page, pin_id: str):
    data = page.evaluate(
        """(targetPinId) => {
        const result = {
          visual: [],
          title: "",
          description: "",
          ldKeywords: []
        };

        const addText = (arr, v) => {
          if (typeof v === "string") {
            const t = v.trim();
            if (t) arr.push(t);
            return;
          }
          if (v && typeof v === "object") {
            const t = (v.label || v.text || v.name || v.value || "").toString().trim();
            if (t) arr.push(t);
          }
        };

        const readVisualArrayFromText = (text, keyName) => {
          const needle = '"' + keyName + '"';
          const out = [];
          let from = 0;
          while (from < text.length) {
            const k = text.indexOf(needle, from);
            if (k === -1) break;
            let i = k + needle.length;
            while (i < text.length && /\\s/.test(text[i])) i++;
            if (text[i] !== ":") { from = i + 1; continue; }
            i++;
            while (i < text.length && /\\s/.test(text[i])) i++;
            if (text[i] !== "[") { from = i + 1; continue; }

            // Bracket matching for JSON array payload.
            let depth = 0;
            let inStr = false;
            let esc = false;
            const start = i;
            for (; i < text.length; i++) {
              const ch = text[i];
              if (inStr) {
                if (esc) { esc = false; continue; }
                if (ch === "\\\\") { esc = true; continue; }
                if (ch === '"') inStr = false;
                continue;
              }
              if (ch === '"') { inStr = true; continue; }
              if (ch === "[") depth++;
              else if (ch === "]") {
                depth--;
                if (depth === 0) {
                  const arrText = text.slice(start, i + 1);
                  try {
                    const arr = JSON.parse(arrText);
                    if (Array.isArray(arr)) {
                      for (const item of arr) addText(out, item);
                    }
                  } catch (_) {}
                  from = i + 1;
                  break;
                }
              }
            }
            if (i >= text.length) break;
          }
          return out;
        };

        // 1) Read JSON-LD keywords/title/description when available.
        const ldScripts = document.querySelectorAll('script[type="application/ld+json"]');
        for (const s of ldScripts) {
          try {
            const parsed = JSON.parse(s.textContent || "{}");
            const entries = Array.isArray(parsed) ? parsed : [parsed];
            for (const e of entries) {
              if (!e || typeof e !== "object") continue;
              if (!result.title && typeof e.headline === "string") result.title = e.headline;
              if (!result.title && typeof e.name === "string") result.title = e.name;
              if (!result.description && typeof e.description === "string") result.description = e.description;
              if (typeof e.keywords === "string") {
                for (const p of e.keywords.split(",")) addText(result.ldKeywords, p);
              } else if (Array.isArray(e.keywords)) {
                for (const p of e.keywords) addText(result.ldKeywords, p);
              }
            }
          } catch (_) {}
        }

        // 1b) Parse raw script payloads for visualAnnotation arrays.
        const allScripts = document.querySelectorAll("script");
        for (const s of allScripts) {
          const txt = s.textContent || "";
          if (!txt) continue;
          if (txt.includes("visualAnnotation")) {
            const arr = readVisualArrayFromText(txt, "visualAnnotation");
            for (const v of arr) addText(result.visual, v);
          }
          if (txt.includes("visual_annotation")) {
            const arr = readVisualArrayFromText(txt, "visual_annotation");
            for (const v of arr) addText(result.visual, v);
          }
        }

        // 2) Deep-scan in-memory page state for exact pin visualAnnotation.
        const roots = [];
        if (window.__PWS_DATA__) roots.push(window.__PWS_DATA__);
        if (window.__PWS_INITIAL_PROPS__) roots.push(window.__PWS_INITIAL_PROPS__);
        if (window.__INITIAL_STATE__) roots.push(window.__INITIAL_STATE__);
        if (window.__NEXT_DATA__) roots.push(window.__NEXT_DATA__);

        const seen = new Set();
        const queue = [...roots];
        let steps = 0;
        while (queue.length && steps < 120000) {
          steps++;
          const node = queue.shift();
          if (!node || typeof node !== "object") continue;
          if (seen.has(node)) continue;
          seen.add(node);

          // If this object looks like the target pin, capture title/description.
          const id = (node.id || node.pinId || node.pin_id || node.pin_id_str || "").toString();
          const isTargetPin = id === targetPinId;
          if (isTargetPin) {
            if (!result.title && typeof node.title === "string") result.title = node.title;
            if (!result.description && typeof node.description === "string") result.description = node.description;
          }

          // Capture visualAnnotation arrays.
          if (Array.isArray(node.visualAnnotation)) {
            for (const item of node.visualAnnotation) addText(result.visual, item);
          }
          if (Array.isArray(node.visual_annotation)) {
            for (const item of node.visual_annotation) addText(result.visual, item);
          }

          // Traverse children.
          if (Array.isArray(node)) {
            for (const child of node) queue.push(child);
          } else {
            for (const k of Object.keys(node)) {
              const v = node[k];
              if (v && typeof v === "object") queue.push(v);
            }
          }
        }

        // 3) DOM fallback: title/description visible on pin page.
        if (!result.title) {
          const t = document.querySelector("h1");
          if (t && t.textContent) result.title = t.textContent.trim();
        }
        if (!result.description) {
          const m = document.querySelector('meta[name="description"]');
          if (m && m.getAttribute("content")) result.description = m.getAttribute("content").trim();
        }

        return result;
      }""",
        pin_id,
    )

    exact_keywords = clean_unique(data.get("visual", []))
    # If visual annotations are missing, use JSON-LD keywords as closest pin-specific fallback.
    if not exact_keywords:
        exact_keywords = clean_unique(data.get("ldKeywords", []))

    return {
        "keywords": exact_keywords,
        "title": (data.get("title") or "").strip(),
        "description": (data.get("description") or "").strip(),
    }


def build_keywords_from_text(title: str, description: str):
    text = f"{title} {description}".strip().lower()
    words = re.findall(r"[a-z0-9]+", text)
    stop = {
        "the", "and", "for", "with", "from", "that", "this", "into", "your",
        "you", "are", "was", "were", "have", "has", "had", "its", "it's",
        "our", "out", "in", "on", "of", "to", "a", "an", "by", "or",
    }
    tokens = [w for w in words if len(w) > 2 and w not in stop]
    phrases = []
    for i in range(len(tokens) - 1):
        phrases.append(tokens[i] + " " + tokens[i + 1])
    for i in range(len(tokens) - 2):
        phrases.append(tokens[i] + " " + tokens[i + 1] + " " + tokens[i + 2])
    return clean_unique(phrases)[:30]


def extract_suggestions(pin_id: str):
    url = f"https://www.pinterest.com/pin/{pin_id}/"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=40)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:
                pass
            page.wait_for_timeout(1800)

            extracted = extract_exact_pin_keywords(page, pin_id)
            keywords = extracted["keywords"]
            print(f"Debug: exact pin keywords = {len(keywords)}")
            if extracted["title"]:
                print(f"Debug: title = {extracted['title']}")
            if not keywords:
                keywords = build_keywords_from_text(extracted["title"], extracted["description"])
                print(f"Debug: fallback text keywords = {len(keywords)}")
            return keywords
        finally:
            context.close()
            browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pin-id")
    args = parser.parse_args()

    try:
        pin_id = validate_pin_id(args.pin_id or input("Enter Pinterest Pin ID: ").strip())
        keywords = extract_suggestions(pin_id)
        print("\nKeywords:")
        print(", ".join(keywords) if keywords else "No exact pin keywords found")
    except ValueError as exc:
        print(f"Input Error: {exc}")
        sys.exit(1)
    except PlaywrightTimeoutError:
        print("Error: Pinterest page load timed out.")
        sys.exit(2)
    except Exception as exc:
        print(f"Error: {exc}")
        sys.exit(3)


if __name__ == "__main__":
    main()
