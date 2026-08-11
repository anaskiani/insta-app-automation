import hashlib
import random
import sys
import time
import tkinter as tk
from tkinter import simpledialog
import uiautomator2 as u2
import adbutils
import csv
import os
from datetime import datetime

# Configure stdout / stderr encoding for UTF-8 & emojis on Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "automation.log")


class DualLogger:
    """Redirects all terminal output to both the console and a persistent log file."""
    def __init__(self, filepath):
        self.terminal = sys.stdout
        self.filepath = filepath
        self._file = None
        self._open_file()

    def _open_file(self):
        try:
            self._file = open(self.filepath, "a", encoding="utf-8", buffering=1)
        except Exception:
            self._file = None

    def write(self, message):
        try:
            if self.terminal:
                self.terminal.write(message)
                self.terminal.flush()
        except Exception:
            pass

        try:
            if self._file:
                self._file.write(message)
                self._file.flush()
        except Exception:
            pass

    def flush(self):
        try:
            if self.terminal:
                self.terminal.flush()
        except Exception:
            pass
        try:
            if self._file:
                self._file.flush()
        except Exception:
            pass


# Enable dual logging to automation.log
sys.stdout = DualLogger(LOG_FILE)


# ==========================================
# 1. USER INPUT GUI
# ==========================================

def parse_duration(val_str, unit_str="minutes"):
    """Convert numeric string and unit ('minutes' or 'hours') to float minutes."""
    try:
        raw_val = float(val_str)
        if raw_val <= 0:
            raw_val = 45.0
    except ValueError:
        raw_val = 45.0

    unit_clean = str(unit_str).strip().lower()
    if unit_clean in ["h", "hr", "hrs", "hour", "hours", "2"]:
        return raw_val * 60.0, f"{raw_val:g} hour(s) ({raw_val * 60.0:.0f} mins)"
    else:
        return raw_val, f"{raw_val:g} minute(s)"


def show_input_gui(default_username="ishowspeed", default_val="45", default_unit="Minutes"):
    """Display a popup configuration dialog to select target user, duration, and unit (Minutes/Hours)."""
    result = {"username": None, "duration_mins": None, "display_text": None, "cancelled": False}

    root = tk.Tk()
    root.title("Instagram Automation Setup")
    root.resizable(False, False)
    root.attributes("-topmost", True)

    window_width = 380
    window_height = 270

    # Center window
    root.update_idletasks()
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    x = max(0, (screen_w // 2) - (window_width // 2))
    y = max(0, (screen_h // 2) - (window_height // 2))
    root.geometry(f"{window_width}x{window_height}+{x}+{y}")

    # Username Field
    lbl_user = tk.Label(root, text="Target Instagram Username:", font=("Arial", 10, "bold"))
    lbl_user.pack(anchor="w", padx=20, pady=(15, 4))
    entry_user = tk.Entry(root, font=("Arial", 11))
    entry_user.insert(0, default_username)
    entry_user.pack(fill="x", padx=20)
    entry_user.focus_set()

    # Duration Field & Unit Selection
    lbl_dur = tk.Label(root, text="Run Duration:", font=("Arial", 10, "bold"))
    lbl_dur.pack(anchor="w", padx=20, pady=(12, 4))

    frame_dur = tk.Frame(root)
    frame_dur.pack(fill="x", padx=20)

    entry_dur = tk.Entry(frame_dur, font=("Arial", 11), width=8)
    entry_dur.insert(0, str(default_val))
    entry_dur.pack(side="left", padx=(0, 15))

    unit_var = tk.StringVar(value=default_unit)
    r_min = tk.Radiobutton(frame_dur, text="Minutes", variable=unit_var, value="Minutes", font=("Arial", 10))
    r_min.pack(side="left", padx=5)
    r_hr = tk.Radiobutton(frame_dur, text="Hours", variable=unit_var, value="Hours", font=("Arial", 10))
    r_hr.pack(side="left", padx=5)

    def on_submit():
        user = entry_user.get().strip() or default_username
        dur_raw = entry_dur.get().strip() or str(default_val)
        unit = unit_var.get()

        total_mins, disp = parse_duration(dur_raw, unit)
        result["username"] = user
        result["duration_mins"] = max(0.5, total_mins)
        result["display_text"] = disp
        root.destroy()

    def on_cancel():
        result["cancelled"] = True
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_cancel)

    # Action Buttons
    frame_btn = tk.Frame(root)
    frame_btn.pack(side="bottom", fill="x", padx=20, pady=18)

    btn_cancel = tk.Button(frame_btn, text="Cancel", command=on_cancel, width=9, font=("Arial", 10))
    btn_cancel.pack(side="right", padx=(8, 0))

    btn_ok = tk.Button(frame_btn, text="Start Bot ▶", command=on_submit, width=14, bg="#0084ff", fg="white", font=("Arial", 10, "bold"))
    btn_ok.pack(side="right")

    root.bind("<Return>", lambda event: on_submit())
    root.mainloop()

    return result


def get_user_inputs(default_username="ishowspeed", default_duration_val="45", default_unit="Minutes"):
    """
    Prompt user for target Instagram username and session runtime (Minutes or Hours).
    Supports CLI arguments: python refectored.py [username] [duration] [unit]
    e.g. `python refectored.py neymarjr 2 hours` or `python refectored.py ishowspeed 30 minutes`
    """
    username = None
    duration_mins = None
    display_text = None

    # 1. CLI Arguments Parsing
    if len(sys.argv) > 1 and sys.argv[1].strip():
        username = sys.argv[1].strip()

    if len(sys.argv) > 2 and sys.argv[2].strip():
        dur_arg = sys.argv[2].strip()
        unit_arg = sys.argv[3].strip() if len(sys.argv) > 3 else "minutes"
        # Check shorthand like "2h" or "45m"
        if dur_arg.lower().endswith("h"):
            dur_arg = dur_arg[:-1]
            unit_arg = "hours"
        elif dur_arg.lower().endswith("m"):
            dur_arg = dur_arg[:-1]
            unit_arg = "minutes"

        duration_mins, display_text = parse_duration(dur_arg, unit_arg)

    if username and duration_mins is not None:
        return username, max(0.5, duration_mins), display_text

    # 2. Tkinter GUI Dialog
    try:
        gui_res = show_input_gui(
            default_username=username if username else default_username,
            default_val=default_duration_val,
            default_unit=default_unit
        )
        if not gui_res.get("cancelled") and gui_res.get("username"):
            return gui_res["username"], gui_res["duration_mins"], gui_res["display_text"]
    except Exception as e:
        print(f"GUI Dialog note: {e}")

    # 3. Terminal Fallback
    if not username:
        try:
            val = input(f"Enter target Instagram username (default '{default_username}'): ").strip()
            username = val if val else default_username
        except Exception:
            username = default_username

    if duration_mins is None:
        try:
            dur_raw = input(f"Enter duration value (default '{default_duration_val}'): ").strip()
            dur_raw = dur_raw if dur_raw else default_duration_val
            
            unit_input = input("Select duration unit ([1] Minutes, [2] Hours) [default=1]: ").strip()
            unit_chosen = "hours" if unit_input in ["2", "h", "hour", "hours"] else "minutes"
            
            duration_mins, display_text = parse_duration(dur_raw, unit_chosen)
        except Exception:
            duration_mins, display_text = parse_duration(default_duration_val, default_unit)

    return username, max(0.5, duration_mins), display_text


# ==========================================
# 2. AUTOMATION STEPS
# ==========================================

def navigate_to_home(d):
    print("\n--- Navigating to Home Feed ---")
    for _ in range(4):
        if d(className="android.widget.EditText").exists:
            d.press("back")
            wait_until(lambda: not d(className="android.widget.EditText").exists, timeout=2.0)

        feed_tab = d(resourceId="com.instagram.android:id/feed_tab")
        if not feed_tab.exists:
            feed_tab = d(description="Home")
        if not feed_tab.exists:
            feed_tab = d(descriptionContains="Home")

        if feed_tab.exists(timeout=1.5):
            print("Home tab found! Clicking...")
            feed_tab.click()
            wait_until(lambda: is_on_profile_grid(d) or d(resourceId="com.instagram.android:id/feed_tab").exists, timeout=3.5)
            print("Returned to Home feed!")
            return True

        print("Pressing back to escape current screen...")
        d.press("back")
        wait_until(lambda: not d(className="android.widget.EditText").exists, timeout=1.5)

    return False


def search_and_open_profile(d, username):
    print(f"\n[1/6] Searching for '{username}'...")

    search_tab = d(resourceId="com.instagram.android:id/search_tab")
    if not search_tab.exists:
        search_tab = d(descriptionContains="Search")

    if not search_tab.exists:
        navigate_to_home(d)
        search_tab = d(resourceId="com.instagram.android:id/search_tab")
        if not search_tab.exists:
            search_tab = d(descriptionContains="Search")

    if not search_tab.exists(timeout=3.0):
        print("❌ Could not find Search tab.")
        return False

    search_tab.click()
    wait_until(lambda: d(resourceId="com.instagram.android:id/action_bar_search_edit_text").exists
               or d(className="android.widget.EditText").exists
               or d(textContains="Search").exists, timeout=3.0)

    search_box = d(resourceId="com.instagram.android:id/action_bar_search_edit_text")
    if not search_box.exists(timeout=3.0):
        search_box = d(className="android.widget.EditText")
    if not search_box.exists(timeout=3.0):
        search_box = d(textContains="Search")

    if not search_box.exists(timeout=3.0):
        print("❌ Could not find Search box.")
        return False

    search_box.click()
    wait_until(lambda: d(className="android.widget.EditText").exists, timeout=2.0)

    search_input = d(className="android.widget.EditText")
    if not search_input.exists:
        search_input = search_box

    search_input.set_text(username)
    wait_until(lambda: d(resourceId="com.instagram.android:id/row_search_user_username").exists
               or d(text=username.lower()).exists
               or d(textContains=username.lower()).exists, timeout=4.0)
    d.press("enter")
    wait_until(lambda: d(text="Accounts").exists or d(resourceId="com.instagram.android:id/row_search_user_username").exists, timeout=3.0)

    accounts_tab = d(text="Accounts")
    if accounts_tab.exists(timeout=3.0):
        accounts_tab.click()
        wait_until(lambda: d(resourceId="com.instagram.android:id/row_search_user_username").exists
                   or d(text=username.lower()).exists, timeout=2.5)

    time.sleep(1.0)
    uname = username.lower()

    def find_result_row():
        candidates = [
            d(resourceId="com.instagram.android:id/row_search_user_username", text=uname),
            d(resourceId="com.instagram.android:id/row_search_user_username", textContains=uname),
            d(resourceId="com.instagram.android:id/row_search_user_username"),
            d(text=uname, className="android.widget.TextView"),
            d.xpath(f'//android.widget.TextView[@text="{uname}"]'),
        ]
        for idx, cand in enumerate(candidates):
            if check_exists(cand, timeout=0.8):
                print(f"  🎯 Result row located via selector #{idx + 1}.")
                return cand
        return None

    def is_edittext(el):
        try:
            return "EditText" in (el.info.get("className") or "")
        except Exception:
            return False

    def keyboard_open():
        return (d(resourceId="android:id/inputArea").exists
                or d(resourceIdMatches=".*:id/inputArea").exists)

    def profile_opened():
        has_profile_ui = (
            d(resourceId="com.instagram.android:id/profile_header_follow_button").exists
            or d(descriptionContains="Follow").exists
            or d(descriptionContains="Following").exists
            or d(resourceId="com.instagram.android:id/profile_header").exists
            or is_on_profile_grid(d)
            or is_post_or_reel_loaded(d)
        )
        search_gone = not d(resourceId="com.instagram.android:id/row_search_user_username").exists
        return has_profile_ui and search_gone

    def click_row(retry_mode=False):
        row = find_result_row()
        if row is None:
            return False

        if is_edittext(row):
            print("  ⚠️ Selector resolved to the search box — refusing to click it.")
            return False

        if not retry_mode:
            row.click()
            return True

        try:
            row_container = d.xpath(
                f'//android.widget.TextView[@text="{uname}"]'
                f'/ancestor::*[@clickable="true"][1]'
            )
            if row_container.exists:
                row_container.click()
                return True
        except Exception:
            pass

        try:
            b = row.info["bounds"]
            cy = (b["top"] + b["bottom"]) // 2
            cx = max(20, b["left"] - 60)
            d.click(cx, cy)
            return True
        except Exception:
            row.click()
            return True

    print(f"Opening profile: {username}")
    for attempt in range(2):
        if attempt == 1:
            print("  🔄 Retry: clearing keyboard (safely) and nudging UI...")
            if keyboard_open():      
                d.press("back")      
                time.sleep(0.6)
            try:
                w, h = d.window_size()
                d.swipe(w // 2, int(h * 0.42), w // 2, int(h * 0.50), duration=0.10)
            except Exception:
                pass
            time.sleep(0.6)

        if not click_row(retry_mode=(attempt == 1)):
            print(f"❌ Search result for '{username}' not found.")
            continue

        opened = bool(wait_until(profile_opened, timeout=4.0))
        if opened:
            print(f"✅ Profile '{username}' successfully opened.")
            return True

        time.sleep(1.0)

    print(f"❌ Failed to open profile '{username}' after retries.")
    return False


def is_private_account(d):
    if d(textContains="This account is private").exists(timeout=2.0):
        return True
    return False


def follow_user(d):
    print("\n[2/6] Checking Follow button...")
    follow_btn = d(text="Follow")
    if follow_btn.exists(timeout=3.0):
        print("Follow button found! Clicking...")
        follow_btn.click()
        wait_until(lambda: not d(text="Follow").exists, timeout=3.0)
        print("✅ Account followed.")
    else:
        print("Follow button not found (already following or unavailable).")


def check_exists(element, timeout=2.0):
    if hasattr(element, "exists"):
        if callable(element.exists):
            return element.exists(timeout=timeout)
        return bool(element.exists)
    return False


def wait_until(predicate, timeout=5.0, interval=0.18):
    end = time.time() + float(timeout)
    while time.time() < end:
        try:
            if predicate():
                return True
        except Exception:
            pass
        time.sleep(interval)
    return False


def is_story_view_open(d):
    story_selectors = [
        (d(resourceId="com.instagram.android:id/segment_progress_bar"), "segment_progress_bar"),
        (d(resourceId="com.instagram.android:id/reel_viewer_progress_bar"), "reel_viewer_progress_bar"),
        (d.xpath('//*[@resource-id="com.instagram.android:id/reel_viewer_progress_bar"]'), "reel_viewer_progress_bar_xpath"),
        (d(resourceId="com.instagram.android:id/reel_viewer_content_layout"), "reel_viewer_content_layout"),
        (d(resourceId="com.instagram.android:id/reel_viewer_media_layout"), "reel_viewer_media_layout"),
        (d(resourceId="com.instagram.android:id/reel_item_toolbar_container"), "reel_item_toolbar_container"),
        (d(resourceId="com.instagram.android:id/toolbar_like_button"), "toolbar_like_button"),
        (d(className="android.widget.ImageView", resourceId="com.instagram.android:id/toolbar_like_button"), "toolbar_like_imageview"),
        (d.xpath('//*[@resource-id="com.instagram.android:id/toolbar_like_button"]'), "toolbar_like_button_xpath"),
        (d(resourceId="com.instagram.android:id/message_composer_container"), "message_composer_container"),
        (d(className="android.widget.Button", resourceId="com.instagram.android:id/message_composer_container"), "message_composer_button"),
        (d.xpath('//*[@resource-id="com.instagram.android:id/message_composer_container"]'), "message_composer_container_xpath"),
        (d(resourceId="com.instagram.android:id/comment_composer_container"), "comment_composer_container"),
        (d.xpath('//*[@resource-id="com.instagram.android:id/comment_composer_container"]'), "comment_composer_container_xpath"),
        (d(descriptionContains="Send message or reaction"), "send_message_or_reaction"),
        (d(textContains="Send message"), "send_message_text"),
        (d(descriptionContains="Like Story"), "like_story_description"),
    ]

    for selector, _name in story_selectors:
        if check_exists(selector, timeout=1.0):
            return True
    return False


def wait_for_story_open(d, timeout=10):
    return wait_until(lambda: is_story_view_open(d), timeout=timeout, interval=0.18)


def wait_for_profile_grid(d, timeout=15):
    return wait_until(lambda: is_on_profile_grid(d), timeout=timeout, interval=0.25)


def click_story_like_button(d):
    candidate_specs = [
        {"resourceId": "com.instagram.android:id/toolbar_like_button"},
        {"xpath": '//*[@resource-id="com.instagram.android:id/toolbar_like_button"]'},
        {"className": "android.widget.ImageView", "resourceId": "com.instagram.android:id/toolbar_like_button"},
        {"descriptionContains": "Like Story"},
        {"textContains": "Like"},
    ]

    allowed_kwargs = {"resourceId", "className", "descriptionContains", "textContains", "text", "description", "packageName"}

    for spec in candidate_specs:
        if "xpath" in spec:
            candidate = d.xpath(spec["xpath"])
        else:
            kwargs = {k: v for k, v in spec.items() if k in allowed_kwargs}
            if not kwargs:
                continue
            candidate = d(**kwargs)

        if not check_exists(candidate, timeout=0.8):
            continue

        try:
            candidate.click()
            return True
        except Exception:
            wait_until(lambda: True, timeout=0.25)
            if "xpath" in spec:
                candidate = d.xpath(spec["xpath"])
            else:
                candidate = d(**kwargs)

            if check_exists(candidate, timeout=0.6):
                try:
                    candidate.click()
                    return True
                except Exception:
                    pass

    return False


def close_story_viewer(d):
    print("  🔄 Attempting to close story viewer manually...")
    close_specs = [
        {"resourceId": "com.instagram.android:id/reel_close_button"},
        {"resourceId": "com.instagram.android:id/close_button"},
        {"descriptionContains": "Close"},
        {"descriptionContains": "Dismiss"},
    ]
    
    close_btn = find_first(d, close_specs, wait_first=0.5)
    if close_btn is not None:
        try:
            close_btn.click()
            time.sleep(1.0)
            return
        except Exception:
            pass

    print("  ↕️ Swiping down to close story...")
    try:
        w, h = d.window_size()
        d.swipe(w // 2, int(h * 0.4), w // 2, int(h * 0.9), duration=0.3)
        time.sleep(1.0)
    except Exception as e:
        print(f"  ⚠️ Swipe down failed: {e}")


def watch_story(d, message_text="hi"):
    print("\n[3/5] Checking for Stories...")
    ring = d(resourceId="com.instagram.android:id/reel_ring")
    if not check_exists(ring, timeout=2.0):
        print("No story ring detected on profile. Skipping story step.")
        return

    print("Story ring detected. Opening story...")
    if hasattr(ring, "click") and callable(ring.click):
        ring.click()
    else:
        ring[0].click()

    if not wait_for_story_open(d, timeout=8):
        print("❌ Story did not open within timeout. Skipping story step.")
        return

    if click_story_like_button(d):
        print("  ❤️ Story liked successfully.")
    else:
        print("  ⚠️ Story is open but like button was not detected or could not be clicked.")

    print("  ⏳ Waiting up to 9.5 seconds for the profile grid to return automatically...")
    grid_returned = wait_for_profile_grid(d, timeout=9.5)
    
    if grid_returned:
        print("✅ Story ended and profile grid is visible again.")
        return

    print("⚠️ Profile grid did not reappear within 9.5s. Assuming multiple stories.")
    
    if is_story_view_open(d):
        close_story_viewer(d)
        if wait_for_profile_grid(d, timeout=3):
            print("✅ Recovered to profile grid after manual swipe close.")
            return

    if return_to_profile_grid(d):
        print("✅ Recovered to profile grid via back presses.")
    else:
        print("❌ Could not recover to profile grid after story.")


POSITIVE_COMMENTS = [
    "This is fire! 🔥", "Such great energy! 🙌", "Really loving this! ❤️",
    "Pure vibes, keep posting! 🎉", "You have amazing content! 💯", "That look is on point! 👌",
    "So inspiring, thank you! 🌟", "The edit is clean! ✨", "Absolutely loving this feed! 😍",
    "Next level content! 🚀", "This made my day! 😊", "Keep the good posts coming! 👍"
]
random.shuffle(POSITIVE_COMMENTS)
comment_counter = 0


def is_video_or_reel(d):
    if d(resourceId="com.instagram.android:id/clips_video_container").exists: return True
    if d(resourceId="com.instagram.android:id/clips_viewer_view_pager").exists: return True
    if d(resourceId="com.instagram.android:id/video_container").exists: return True
    if d(resourceId="com.instagram.android:id/sound_button").exists: return True
    if d(textContains="Original audio").exists: return True
    return False


def is_post_or_reel_loaded(d):
    post_loaded = (
        d(resourceId="com.instagram.android:id/row_feed_view_group_buttons").exists or
        d(resourceId="com.instagram.android:id/row_feed_button_comment").exists or
        d(resourceId="com.instagram.android:id/row_feed_photo").exists
    )
    return post_loaded or is_video_or_reel(d)


def wait_for_post_or_reel(d, timeout=6):
    return wait_until(lambda: is_post_or_reel_loaded(d), timeout=timeout, interval=0.18)


def get_grid_hash(d):
    try:
        pil_img = d.screenshot()
        w, h = pil_img.size
        crop_img = pil_img.crop((0, int(h * 0.40), w, h))
        thumb = crop_img.convert("L").resize((32, 32))
        return hashlib.md5(thumb.tobytes()).hexdigest()
    except Exception:
        return None


TIMING_CSV = os.path.join(os.path.dirname(__file__), "timings.csv")

def init_timing_log():
    if not os.path.exists(TIMING_CSV):
        with open(TIMING_CSV, "w", newline='', encoding='utf-8') as fh:
            writer = csv.writer(fh)
            writer.writerow(["timestamp", "item_index", "item_type", "open_time", "pause_time", "pause_success", "comment_ui_time", "comment_time", "like_time", "return_time", "total_time"])


def append_timing_row(item_index, item_type, open_time, pause_time, pause_success, comment_ui_time, comment_time, like_time, return_time, total_time):
    ts = datetime.now().isoformat()
    row = [ts, item_index, item_type, f"{open_time:.3f}", f"{pause_time:.3f}", str(bool(pause_success)), f"{comment_ui_time:.3f}", f"{comment_time:.3f}", f"{like_time:.3f}", f"{return_time:.3f}", f"{total_time:.3f}"]
    try:
        with open(TIMING_CSV, "a", newline='', encoding='utf-8') as fh:
            writer = csv.writer(fh)
            writer.writerow(row)
    except Exception:
        pass


def quick(elem, timeout=0.25):
    try: return check_exists(elem, timeout=timeout)
    except Exception: return False


def find_first(d, specs, wait_first=0.20):
    end = time.time() + float(wait_first)
    while time.time() < end:
        for spec in specs:
            try:
                candidate = d.xpath(spec['xpath']) if 'xpath' in spec else d(**{k: v for k, v in spec.items()})
                if check_exists(candidate, timeout=0.12): return candidate
            except Exception: continue
        time.sleep(0.06)
    return None


def reel_exposes_play_control(d):
    candidates = [
        d(resourceId="com.instagram.android:id/clips_play_button"),
        d(resourceId="com.instagram.android:id/clips_player_play_button"),
        d(descriptionContains="Play video"), d(descriptionContains="Play"),
    ]
    return any(quick(c, timeout=0.18) for c in candidates)


def post_comment(d):
    global comment_counter
    start_time = time.time()
    print("\n[Comment] Attempting to post a comment...")

    comment_btn = d.xpath('//*[@resource-id="com.instagram.android:id/row_feed_button_comment"]')
    if not check_exists(comment_btn): comment_btn = d(resourceId="com.instagram.android:id/row_feed_button_comment")
    if not check_exists(comment_btn): comment_btn = d(resourceId="com.instagram.android:id/comment_button")
    if not check_exists(comment_btn): comment_btn = d(descriptionContains="Comment")

    if not check_exists(comment_btn, timeout=1.0):
        return 0.0, 0.0

    comment_btn.click()
    t_ui_start = time.time()
    wait_until(lambda: d(resourceId="com.instagram.android:id/layout_comment_thread_edittext_multiline").exists
               or d(className="android.widget.EditText").exists
               or d(resourceId="com.instagram.android:id/edittext_container").exists, timeout=1.0)

    comment_input = d(resourceId="com.instagram.android:id/layout_comment_thread_edittext_multiline")
    if not check_exists(comment_input, timeout=0.4): comment_input = d(className="android.widget.EditText")
    if not check_exists(comment_input, timeout=0.4): comment_input = d.xpath('//*[@resource-id="com.instagram.android:id/edittext_container"]')
    if not check_exists(comment_input, timeout=0.4): comment_input = d(resourceId="com.instagram.android:id/edittext_container")

    if not check_exists(comment_input, timeout=0.6):
        if d(className="android.widget.EditText").exists(timeout=0.3):
            d.press("back")
            wait_until(lambda: not d(className="android.widget.EditText").exists, timeout=1.0)
        return 0.0, 0.0

    comment_input.click()
    wait_until(lambda: d(className="android.widget.EditText").exists, timeout=0.8)
    comment_ui_time = time.time() - t_ui_start

    chosen_comment = POSITIVE_COMMENTS[comment_counter % len(POSITIVE_COMMENTS)]
    comment_counter += 1
    print(f"  ✍️ Typing comment #{comment_counter}: '{chosen_comment}'")

    edit_text = d(className="android.widget.EditText")
    if check_exists(edit_text, timeout=0.6):
        try: edit_text.set_text(chosen_comment)
        except Exception: d.send_keys(chosen_comment)
    else:
        d.send_keys(chosen_comment)

    wait_until(lambda: d(text="Post").exists or d(descriptionContains="Post").exists
               or d(resourceId="com.instagram.android:id/layout_comment_thread_post_button").exists, timeout=1.0)

    post_btn = d(text="Post")
    if not check_exists(post_btn, timeout=0.3): post_btn = d(descriptionContains="Post")
    if not check_exists(post_btn, timeout=0.3): post_btn = d(resourceId="com.instagram.android:id/layout_comment_thread_post_button")

    if check_exists(post_btn, timeout=0.8):
        post_btn.click()
    else:
        d.press("enter")

    d.press("back")
    wait_until(lambda: not d(className="android.widget.EditText").exists, timeout=0.6)

    if not is_on_profile_grid(d):
        d.press("back")
        wait_until(lambda: is_on_profile_grid(d) or not d(className="android.widget.EditText").exists, timeout=1.0)

    if not is_on_profile_grid(d):
        d.press("back")
        wait_until(lambda: is_on_profile_grid(d), timeout=1.8)
    else:
        wait_until(lambda: True, timeout=0.18)

    elapsed = time.time() - start_time
    return elapsed, comment_ui_time


def like_via_button(d, width, height, resource_id):
    t_start = time.time()
    liked_via_button = False
    like_btn = d(resourceId=resource_id)
    
    if quick(like_btn, timeout=0.3):
        try: desc = (like_btn.info.get("contentDescription") or "").lower()
        except Exception: desc = ""

        if "unlike" in desc or "liked" in desc:
            liked_via_button = True
        else:
            try:
                like_btn.click()
                liked_via_button = True
            except Exception: pass

    if not liked_via_button:
        try: d.double_click(width // 2, height // 2)
        except Exception:
            try: d.click(width // 2, height // 2)
            except Exception: pass

    wait_until(lambda: True, timeout=0.12)
    return time.time() - t_start


def interact_with_reel(d, width, height):
    print("  ▶️ Interacting with reel: pause -> like -> comment -> close")
    start_total = time.time()
    wait_until(lambda: True, timeout=0.40)

    t_pause_start = time.time()
    pause_button = find_first(d, [
        {"resourceId": "com.instagram.android:id/clips_pause_button"},
        {"resourceId": "com.instagram.android:id/clips_player_pause_button"},
        {"descriptionContains": "Pause video"}, {"descriptionContains": "Pause"},
    ], wait_first=0.20)

    pause_success = False
    try:
        if pause_button is not None: pause_button.click()
        else: d.click(width // 2, int(height * 0.52))
        wait_until(lambda: True, timeout=0.12)
        pause_success = reel_exposes_play_control(d)
    except Exception: pass

    pause_time = time.time() - t_pause_start
    like_time = like_via_button(d, width, height, "com.instagram.android:id/like_button")
    comment_time, comment_ui_time = post_comment(d)

    t_close_start = time.time()
    recovered = return_to_profile_grid(d, max_attempts=3)
    close_time = time.time() - t_close_start

    total_time = time.time() - start_total
    return pause_time, like_time, comment_time, close_time, pause_success, comment_ui_time


def is_on_profile_grid(d):
    if is_post_or_reel_loaded(d): return False
    row_items = d.xpath('//*[@resource-id="android:id/list"]/android.widget.LinearLayout[1]/android.widget.FrameLayout').all()
    return len(row_items) >= 2


def return_to_profile_grid(d, max_attempts=6):
    for attempt in range(max_attempts):
        if is_on_profile_grid(d): return True
        if d(className="android.widget.EditText").exists(timeout=0.5):
            d.press("back")
            wait_until(lambda: not d(className="android.widget.EditText").exists, timeout=1.2)
            continue
        d.press("back")
        wait_until(lambda: is_on_profile_grid(d) or not d(className="android.widget.EditText").exists, timeout=1.4)
    return is_on_profile_grid(d)


def scroll_profile_grid(d):
    width, height = d.window_size()
    print("  ⏬ Scrolling profile grid to the next row of posts...")
    
    start_y = int(height * 0.80)
    end_y = int(height * 0.55)
    
    for attempt in range(3):
        before_hash = get_grid_hash(d)
        d.swipe(int(width * 0.5), start_y, int(width * 0.5), end_y, duration=0.4)
        time.sleep(1.2) 
        after_hash = get_grid_hash(d)
        
        if before_hash and after_hash and before_hash != after_hash:
            print("  ✅ Scroll successful, new row loaded.")
            return True
        print(f"  🔄 Screen didn't change (attempt {attempt + 1}), retrying scroll...")
        
    print("  ⚠️ Scroll might not have worked properly.")
    return False


def find_grid_item_by_row_col(d, row, column):
    search_patterns = [
        f"row {row}, column {column}",
        f"Row {row}, Column {column}",
        f"row {row}, Column {column}",
        f"Row {row}, column {column}",
    ]

    for pattern in search_patterns:
        grid_item = d(descriptionContains=pattern)
        if check_exists(grid_item, timeout=1.5):
            return grid_item

    return None


def click_element_center(d, element):
    try:
        element.click()
        return True
    except Exception:
        pass

    try:
        x, y = element.center()
        d.click(x, y)
        return True
    except Exception:
        return False


def open_grid_item(d, row, column, grid_item):
    if not check_exists(grid_item, timeout=1.0):
        return False

    for attempt in range(1, 3):
        print(f"  ▶️ Opening grid item at row {row}, column {column} (attempt {attempt})...")
        if click_element_center(d, grid_item):
            if wait_for_post_or_reel(d, timeout=8):
                return True

        if attempt == 1:
            wait_until(lambda: True, timeout=1.0)
            grid_item = find_grid_item_by_row_col(d, row, column)
        else:
            print("  ❌ Grid item did not open after retry.")
    return False


# ==========================================
# CONTINUOUS WORK LOOP WITH ADAPTIVE BREAKS
# ==========================================
def interact_with_posts_continuous(d, session_start_time, duration_minutes=45):
    print(f"\n[4/5] Opening profile grid & processing posts continuously for {duration_minutes:.1f} minutes...")
    
    SESSION_LIMIT = duration_minutes * 60   # User specified duration in seconds
    WORK_INTERVAL = 10 * 60                 # 10 minutes work before a break
    BREAK_DURATION = 2 * 60                 # 2 minutes break

    width, height = d.window_size()
    successful = 0
    post_index = 1
    last_break_time = session_start_time
    consecutive_skips = 0

    while True:
        current_time = time.time()
        elapsed_total = current_time - session_start_time
        
        # Check if session limit is reached
        if elapsed_total >= SESSION_LIMIT:
            print(f"\n✅ Reached {duration_minutes:.1f}-minute session limit. Finished interacting with {successful} posts/reels!")
            break
            
        # Check if it's time for a 2-minute anti-ban break
        if (current_time - last_break_time >= WORK_INTERVAL) and ((SESSION_LIMIT - elapsed_total) > (BREAK_DURATION + 30)):
            mins_remaining = (SESSION_LIMIT - elapsed_total) / 60
            print(f"\n⏸️ 10 minutes of continuous work reached. Taking a 2-minute break to avoid detection... ({mins_remaining:.1f} mins left in session)")
            time.sleep(BREAK_DURATION)
            last_break_time = time.time()  # Reset the break timer
            print("▶️ Break finished. Resuming automation...")
            
            # Ensure we are still on the grid after waking up
            if not is_on_profile_grid(d):
                return_to_profile_grid(d)

        print(f"\n--- 📝 Processing Post #{post_index} ---")

        if not is_on_profile_grid(d):
            print("  ⚠️ Not on profile grid — attempting recovery...")
            if not return_to_profile_grid(d):
                print("  ❌ Could not recover to profile grid. Stopping.")
                break

        print(f"  Trying grid item #{post_index}...")

        row = (post_index - 1) // 3 + 1
        column = (post_index - 1) % 3 + 1

        if post_index > 1 and (post_index - 1) % 3 == 0:
            scroll_profile_grid(d)
            time.sleep(1.0)

        post_el = find_grid_item_by_row_col(d, row, column)
        
        if not post_el:
            print(f"  ⚠️ Grid item #{post_index} not found. Trying a small downward nudge...")
            d.swipe(int(width * 0.5), int(height * 0.70), int(width * 0.5), int(height * 0.55), duration=0.3)
            time.sleep(1.0)
            post_el = find_grid_item_by_row_col(d, row, column)

        if not post_el:
            consecutive_skips += 1
            print(f"  ❌ Grid item #{post_index} still not found. Skipping. (Consecutive skips: {consecutive_skips})")
            if consecutive_skips >= 9:
                print("❌ Reached the absolute end of the profile's posts or grid is broken. Stopping.")
                break
            post_index += 1
            continue
        else:
            consecutive_skips = 0 # Reset skip counter on successful find

        t_open_start = time.time()
        if not open_grid_item(d, row, column, post_el):
            print(f"  ❌ Post/Reel #{post_index} did not open. Attempting to recover to grid and continue.")
            if not return_to_profile_grid(d):
                print("  ❌ Could not recover to the profile grid after failed open. Stopping.")
                break
            post_index += 1
            continue
        open_time = time.time() - t_open_start

        item_type = "Reel" if is_video_or_reel(d) else "Post"
        print(f"  ℹ️ Detected item type: {item_type}")

        like_time = 0.0
        comment_time = 0.0
        close_time = 0.0
        pause_time = 0.0
        paused = False
        comment_ui_time = 0.0

        if item_type == "Post":
            print("  📷 Skipping carousel swipe; using the first visible image only.")
            print(f"  Liking post #{post_index}...")
            like_time = like_via_button(d, width, height, "com.instagram.android:id/row_feed_button_like")
            print(f"  ❤️ Like complete for post #{post_index} (like_time: {like_time:.2f}s)")
            comment_time, comment_ui_time = post_comment(d)
        else:
            pause_time, like_time, comment_time, close_time, paused, comment_ui_time = interact_with_reel(d, width, height)
            print(f"  ❤️ Like complete for reel #{post_index} (like_time: {like_time:.2f}s)")

        t_return_start = time.time()
        if not is_on_profile_grid(d):
            d.press("back")
            wait_until(lambda: is_on_profile_grid(d) or not d(className="android.widget.EditText").exists, timeout=0.8)
        if not is_on_profile_grid(d):
            d.press("back")
            wait_until(lambda: is_on_profile_grid(d) or not d(className="android.widget.EditText").exists, timeout=0.8)
        if not is_on_profile_grid(d):
            d.press("back")
            wait_until(lambda: is_on_profile_grid(d) or not d(className="android.widget.EditText").exists, timeout=0.8)

        recovered = return_to_profile_grid(d)
        close_time = close_time if close_time else (time.time() - t_return_start)
        if not recovered:
            print(f"  ⚠️ Could not confirm return to profile grid after {item_type.lower()} #{post_index}. Stopping.")
            break

        total_time = open_time + like_time + comment_time + close_time
        try:
            append_timing_row(post_index, item_type, open_time, pause_time, paused, comment_ui_time, comment_time, like_time, close_time, total_time)
        except Exception:
            pass

        print(f"  ⏱️ Post#{post_index} timings — open: {open_time:.2f}s, like: {like_time:.2f}s, comment: {comment_time:.2f}s (UI: {comment_ui_time:.2f}s), return: {close_time:.2f}s, total: {total_time:.2f}s")

        successful += 1
        post_index += 1


# ==========================================
# 3. MAIN RUNNER
# ==========================================

def connect_to_emulator(serial=None):
    """
    Connect to BlueStacks / Android emulator robustly.
    Handles multiple serials (e.g. localhost TCP + emulator console) automatically.
    """
    if serial:
        print(f"Connecting to specified device serial: {serial}...")
        return u2.connect(serial)

    try:
        device_list = adbutils.adb.device_list()
        
        # If no device connected via ADB, try common emulator ports
        if not device_list:
            for addr in ["127.0.0.1:5555", "127.0.0.1:5554"]:
                try:
                    adbutils.adb.connect(addr)
                except Exception:
                    pass
            device_list = adbutils.adb.device_list()

        if device_list:
            chosen = device_list[0].serial
            print(f"Detected {len(device_list)} device(s): {[dev.serial for dev in device_list]}. Connecting to '{chosen}'...")
            return u2.connect(chosen)
    except Exception as e:
        print(f"Auto-detection warning: {e}. Falling back to default u2.connect()...")

    return u2.connect()


def main():
    username, duration_mins, display_text = get_user_inputs(default_username="ishowspeed", default_duration_val="45", default_unit="Minutes")
    if not username:
        print("No target username provided. Exiting.")
        return

    disp_str = display_text if display_text else f"{duration_mins:.1f} minutes"
    print(f"\n{'='*60}")
    print(f"📌 Session started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"👤 Target Profile:     @{username}")
    print(f"⏱️ Session Runtime:    {disp_str}")
    print(f"📝 Logging saved to:   {LOG_FILE}")
    print(f"📊 Timing CSV:         {TIMING_CSV}")
    print(f"{'='*60}\n")
    print(f"Connecting to Android Emulator via uiautomator2...")
    d = connect_to_emulator()
    try:
        init_timing_log()
    except Exception:
        pass

    if not search_and_open_profile(d, username):
        print("❌ Failed to search and open profile. Aborting.")
        return

    if is_private_account(d):
        print(f"🔒 Profile '{username}' is PRIVATE. Skipping further actions.")
        navigate_to_home(d)
        return

    # Start the session clock
    session_start_time = time.time()
    
    follow_user(d)
    watch_story(d, "hi")
    
    # Run continuous loop with user specified duration
    interact_with_posts_continuous(d, session_start_time, duration_minutes=duration_mins)

    print("\n⏳ Waiting up to 30 seconds before navigating back to Home feed (or until feed is ready)...")
    wait_until(lambda: d(resourceId="com.instagram.android:id/feed_tab").exists or is_on_profile_grid(d), timeout=30)

    navigate_to_home(d)

    print("\n[5/5] All operations completed successfully!")


if __name__ == "__main__":
    main()