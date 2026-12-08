"""Move-In Packing Priority: sorts moving boxes by a priority score with a hand-written Merge Sort
and shows every step in a Gradio app. No sorted() or list.sort() is used."""
import csv
import os
import random
import gradio as gr

MAX_ITEMS = 20
MIN_WEIGHT, MAX_WEIGHT = 0.1, 50.0
HEADERS = ["label", "weight (kg)", "fragility (1-5)", "priority (1-5)"]
SAMPLE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_items.csv")
NAMES = ["Bedding", "Toiletries", "Laptop", "Kitchen plates", "Books", "Winter coats", "Desk lamp",
         "Pots and pans", "Phone chargers", "Picture frames", "Shoes", "Medicine kit", "Board games",
         "Towels", "Glass cups", "Textbooks", "Tool box", "Snacks", "Monitor", "Plants", "Mirror"]


def priority_score(item):
    # Higher score = unpack sooner. Rounded so equal scores compare as equal.
    return round(item["priority"] * 10 + item["fragility"] * 3 + item["weight"] * 0.5, 1)


def is_blank(v):
    return v is None or str(v).strip() in ("", "nan", "None")


def parse_items(rows):
    """Check every table row and turn valid rows into box dicts. Returns (items, errors)."""
    if hasattr(rows, "values") and hasattr(rows, "columns"):  # pandas DataFrame from Gradio
        rows = rows.values.tolist()
    items, errors = [], []
    for n, row in enumerate(rows or [], start=1):
        label, weight, fragility, priority = (list(row) + [None] * 4)[:4]
        if all(is_blank(v) for v in (label, weight, fragility, priority)):
            continue  # skip empty rows
        problems = []
        if is_blank(label):
            problems.append("label is empty")
        try:
            weight = float(weight)
            if not MIN_WEIGHT <= weight <= MAX_WEIGHT:  # also false for NaN
                problems.append(f"weight must be between {MIN_WEIGHT} and {MAX_WEIGHT} kg")
        except (TypeError, ValueError):
            problems.append(f"weight '{weight}' is not a number")
        whole = {}
        for name, raw in (("fragility", fragility), ("priority", priority)):
            try:
                x = float(raw)
                if x != int(x):
                    problems.append(f"{name} must be a whole number (1-5)")
                elif not 1 <= x <= 5:
                    problems.append(f"{name} must be between 1 and 5")
                else:
                    whole[name] = int(x)
            except (TypeError, ValueError, OverflowError):
                problems.append(f"{name} '{raw}' is not a number")
        if problems:
            errors.append(f"Row {n}: " + ", ".join(problems))
        else:
            item = {"id": len(items), "label": str(label).strip(), "weight": round(weight, 1), **whole}
            item["score"] = priority_score(item)
            items.append(item)
    if not errors and not items:
        errors.append("The table is empty. Add a box or click 'Load sample'.")
    if len(items) > MAX_ITEMS:
        errors.append(f"Too many boxes ({len(items)}). Use at most {MAX_ITEMS}.")
    return items, errors


def merge_sort_steps(items):
    """Merge Sort from highest to lowest score. Returns (sorted_list, steps).
    Each step is a snapshot the GUI can draw. Ties keep their original order (stable)."""
    arr, steps = list(items), []

    def record(kind, msg, lo, hi, view, left=(), right=(), merged=(), compare=(), winner=None):
        steps.append({"kind": kind, "message": msg, "lo": lo, "hi": hi, "array": list(view),
                      "left": list(left), "right": list(right), "merged": list(merged),
                      "compare_ids": list(compare), "winner_id": winner})

    def sort(lo, hi):
        if lo >= hi:  # base case: 0 or 1 box is already sorted
            return
        mid = (lo + hi) // 2
        record("split", f"Split positions {lo + 1}-{hi + 1} into {lo + 1}-{mid + 1} and {mid + 2}-{hi + 1}.",
               lo, hi, arr, arr[lo:mid + 1], arr[mid + 1:hi + 1])
        sort(lo, mid)
        sort(mid + 1, hi)
        merge(lo, mid, hi)

    def merge(lo, mid, hi):
        left, right, merged = arr[lo:mid + 1], arr[mid + 1:hi + 1], []
        i = j = 0
        # The picture shows merged boxes first, then boxes still waiting in each half.
        view = lambda: arr[:lo] + merged + left[i:] + right[j:] + arr[hi + 1:]
        while i < len(left) and j < len(right):
            a, b = left[i], right[j]
            if a["score"] >= b["score"]:  # ">=" takes the left box on a tie, so the sort is stable
                win, i = a, i + 1
            else:
                win, j = b, j + 1
            merged.append(win)
            why = "same score, left one goes first" if a["score"] == b["score"] else "higher score goes first"
            record("compare", f"Compare {a['label']} ({a['score']}) with {b['label']} ({b['score']}): "
                   f"{win['label']} goes next, {why}.", lo, hi, view(), left[i:], right[j:], merged,
                   (a["id"], b["id"]), win["id"])
        rest = left[i:] + right[j:]  # one half is empty, copy the rest in order
        if rest:
            merged += rest
            i, j = len(left), len(right)
            record("leftover", "One half is empty. Move the rest in order: "
                   + ", ".join(b["label"] for b in rest) + ".", lo, hi, view(), merged=merged)
        arr[lo:hi + 1] = merged
        record("merged", f"Positions {lo + 1}-{hi + 1} are now sorted.", lo, hi, arr, merged=merged)

    record("start", f"Start: {len(arr)} boxes in the original order.", 0, len(arr) - 1, arr)
    sort(0, len(arr) - 1)
    record("done", "Done! All boxes are sorted from highest to lowest score.", 0, len(arr) - 1, arr, merged=arr)
    return arr, steps


CSS = """
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end;margin:8px 0}
.box{width:92px;border:2px solid #999;border-radius:8px;padding:6px;text-align:center;background:#eee;color:#222;font-size:12px;transition:all .3s}
.bar{background:#8d6e63;border-radius:4px;margin:4px auto 0;width:60%}
.active{background:#e3f2fd;border-color:#1e88e5}
.merged,.done{background:#c8e6c9;border-color:#43a047}
.compare{background:#fff59d;border-color:#f9a825;transform:translateY(-6px)}
.winner{background:#a5d6a7;border-color:#2e7d32;border-width:3px;transform:translateY(-6px)}
.legend span,.chip{display:inline-block;padding:2px 6px;margin:2px;border-radius:6px;border:2px solid #999;color:#222;font-size:12px}
.legend span{transform:none}
.group{display:inline-block;vertical-align:top;margin-right:24px}
.error{font-size:16px;padding:10px;background:#ffebee;color:#b71c1c;border-left:4px solid #e53935;margin:6px 0}
.msg{font-size:16px;padding:8px;background:#fafafa;color:#222;border-left:4px solid #1e88e5;margin:6px 0}
"""
LEGEND = ("<div class='legend'><span style='background:#eee'>waiting</span>"
          "<span class='active'>being worked on</span><span class='compare'>compared</span>"
          "<span class='winner'>moves next</span><span class='merged'>merged</span></div>")


def chips(title, boxes):
    inner = "".join(f"<span class='chip'>{b['label']} ({b['score']})</span>" for b in boxes) or "<i>empty</i>"
    return f"<div class='group'><b>{title}</b><br>{inner}</div>"


def render_step(steps, index):
    """Draw one step as HTML box cards with colours."""
    if not steps:
        return "<p>Click <b>Sort!</b> to start.</p>"
    index = max(0, min(int(index), len(steps) - 1))
    s = steps[index]
    top = max(b["score"] for b in s["array"])
    merged_ids = [b["id"] for b in s["merged"]]
    cards = ""
    for pos, b in enumerate(s["array"]):
        in_range = s["lo"] <= pos <= s["hi"] and s["kind"] != "start"
        if s["kind"] == "done":
            cls = "done"
        elif b["id"] == s["winner_id"]:
            cls = "winner"
        elif b["id"] in s["compare_ids"]:
            cls = "compare"
        elif in_range:
            cls = "merged" if b["id"] in merged_ids else "active"
        else:
            cls = ""
        cards += (f"<div class='box {cls}'><div>{b['label']}</div>"
                  f"<div class='bar' style='height:{10 + int(60 * b['score'] / top)}px'></div>"
                  f"<b>{b['score']}</b><div>P{b['priority']} F{b['fragility']} {b['weight']}kg</div></div>")
    html = f"<div class='msg'><b>Step {index + 1} of {len(steps)}</b>: {s['message']}</div>{LEGEND}<div class='row'>{cards}</div>"
    if s["kind"] == "split":
        html += chips("Left half", s["left"]) + chips("Right half", s["right"])
    elif s["kind"] in ("compare", "leftover"):
        html += chips("Left waiting", s["left"]) + chips("Right waiting", s["right"]) + chips("Merged so far", s["merged"])
    return html


def results_tables(items):
    """Unpack order is the sorted order. Loading order is the reverse: the lowest score goes in the truck first."""
    unpack = [[r, b["label"], b["score"], b["priority"], b["fragility"], b["weight"]] for r, b in enumerate(items, 1)]
    pack = [[n, items[k]["label"], items[k]["score"]] for n, k in enumerate(range(len(items) - 1, -1, -1), 1)]
    return unpack, pack


def explain(items, top_n):
    try:
        top_n = max(1, min(int(top_n), len(items)))
    except (TypeError, ValueError):
        top_n = min(3, len(items))
    first, last = items[0], items[-1]
    return (f"### What this means\n**Unpack first (top {top_n}):** {', '.join(b['label'] for b in items[:top_n])}.\n\n"
            f"**{first['label']}** has the highest score ({first['score']}), so load it into the truck last and unpack it first.\n\n"
            f"**{last['label']}** has the lowest score ({last['score']}), so load it first at the back of the truck.")


def random_box(name=None):
    return [name or random.choice(NAMES), round(random.uniform(1, 25), 1), random.randint(1, 5), random.randint(1, 5)]


def random_rows(count=8):
    names = list(NAMES)
    random.shuffle(names)
    return [random_box(names[k]) for k in range(count)]


def load_sample_rows():
    try:
        with open(SAMPLE_FILE, newline="", encoding="utf-8") as f:
            return [[r["label"], float(r["weight"]), int(r["fragility"]), int(r["priority"])] for r in csv.DictReader(f)]
    except (OSError, KeyError, ValueError):
        return random_rows(6)  # file missing or broken, use random data instead


def to_rows(table):
    if table is None:
        return []
    return table.values.tolist() if hasattr(table, "columns") else [list(r) for r in table]


def on_sort(table, top_n):
    items, errors = parse_items(to_rows(table))
    if errors:
        box = ("<div class='error'><b>⚠️ Please fix your input, then click Sort! again.</b><br>"
               + "<br>".join(errors) + "</div>")
        return [], gr.update(maximum=2, value=1), box, "", [], [], gr.Timer(active=False)
    result, steps = merge_sort_steps(items)
    unpack, pack = results_tables(result)
    return (steps, gr.update(maximum=len(steps), value=1), render_step(steps, 0),
            explain(result, top_n), unpack, pack, gr.Timer(active=False))


def go(steps, index):
    # Draw step "index" (counted from 0). The slider shows it counted from 1.
    index = max(0, min(int(index), len(steps) - 1)) if steps else 0
    return index + 1, render_step(steps, index)


def on_tick(steps, index):
    # Auto play: one step forward, stop at the end.
    if not steps or int(index) >= len(steps):
        return index, render_step(steps, int(index) - 1), gr.Timer(active=False)
    return go(steps, int(index)) + (gr.Timer(active=True),)


INTRO = f"""# 📦 Move-In Packing Priority (Merge Sort)
Find out **which boxes to unpack first** and **which to load into the truck first**.

1. Edit the table, or click **Load sample**, **Random boxes** or **Add a box** (max {MAX_ITEMS}).
Weight: {MIN_WEIGHT} to {MAX_WEIGHT} kg. Fragility: 1 (sturdy) to 5 (very fragile). Priority: 1 (can wait) to 5 (need on day one).
2. Click **Sort!** Score = priority x 10 + fragility x 3 + weight x 0.5. Higher score means unpack sooner.
3. Use **Prev**, **Next**, the slider or **Play** to watch Merge Sort split, compare and merge."""


def build_app():
    with gr.Blocks(title="Packing Priority: Merge Sort", css=CSS) as demo:
        steps = gr.State([])
        gr.Markdown(INTRO)
        with gr.Row():
            sample_btn, random_btn, add_btn = gr.Button("📄 Load sample"), gr.Button("🎲 Random boxes"), gr.Button("➕ Add a box")
        table = gr.Dataframe(headers=HEADERS, datatype=["str", "number", "number", "number"], value=load_sample_rows(),
                             row_count=(1, "dynamic"), col_count=(4, "fixed"), type="array", interactive=True,
                             label="Your boxes (you can type in this table)")
        with gr.Row():
            top_n = gr.Number(value=3, precision=0, minimum=1, maximum=MAX_ITEMS, label="Show top N boxes")
            sort_btn = gr.Button("🔀 Sort!", variant="primary")
        gr.Markdown("## Step by step")
        view = gr.HTML("<p>Click <b>Sort!</b> to start.</p>")
        slider = gr.Slider(1, 2, value=1, step=1, label="Step")
        with gr.Row():
            prev_btn, play_btn, pause_btn = gr.Button("⬅ Prev"), gr.Button("▶ Play"), gr.Button("⏸ Pause")
            next_btn, last_btn = gr.Button("Next ➡"), gr.Button("⏭ Result")
        timer = gr.Timer(0.8, active=False)
        gr.Markdown("## Result")
        explanation = gr.Markdown()
        with gr.Row():
            unpack_table = gr.Dataframe(headers=["rank", "label", "score", "priority", "fragility", "weight"],
                                        label="Unpack order (first = unpack first)", interactive=False)
            pack_table = gr.Dataframe(headers=["load step", "label", "score"],
                                      label="Truck loading order (first = goes in first)", interactive=False)

        sample_btn.click(load_sample_rows, outputs=table)
        random_btn.click(random_rows, outputs=table)
        add_btn.click(lambda t: to_rows(t) + [random_box()], inputs=table, outputs=table)
        sort_btn.click(on_sort, [table, top_n], [steps, slider, view, explanation, unpack_table, pack_table, timer])
        slider.release(lambda s, i: render_step(s, int(i) - 1), [steps, slider], view)
        prev_btn.click(lambda s, i: go(s, int(i) - 2), [steps, slider], [slider, view])
        next_btn.click(lambda s, i: go(s, int(i)), [steps, slider], [slider, view])
        last_btn.click(lambda s: go(s, len(s) - 1), steps, [slider, view])
        play_btn.click(lambda: gr.Timer(active=True), outputs=timer)
        pause_btn.click(lambda: gr.Timer(active=False), outputs=timer)
        timer.tick(on_tick, [steps, slider], [slider, view, timer])
    return demo


if __name__ == "__main__":
    # Render sets the PORT environment variable.
    build_app().launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)))
