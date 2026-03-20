#!/usr/bin/env python3
"""
M365 Copilot Research Agent - Daily Automation
Automatically launches Edge with CDP, connects, and runs research.

Author: patrickshim@microsoft.com
Created for: Demonstration and educational purposes only

DISCLAIMER:
This tool is provided as-is for demonstration purposes only and is not intended
for critical, production, or enterprise use. It is an experimental automation
tool created to showcase M365 Copilot Research Agent capabilities. Use at your
own discretion and risk. No warranties or guarantees are provided.

Usage:
  python copilot_research.py                         # Run once now
  python copilot_research.py --topic "custom text"   # Specific topic
  python copilot_research.py --schedule              # Run daily at 09:00
  python copilot_research.py --schedule --time 08:30 # Run daily at 08:30
  python copilot_research.py --debug                 # Run with screenshots
"""

import asyncio
import random
import argparse
import logging
import subprocess
import urllib.request
import json
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
import time as time_module

# ── Config ────────────────────────────────────────────────────────────────────

SCREENSHOT_DIR = Path("screenshots")
LOG_FILE = Path("copilot_research.log")
CDP_URL = "http://127.0.0.1:9222"
COPILOT_URL = "https://m365.cloud.microsoft/chat"
TOPIC_CONFIG_FILE = Path("research_topic.conf")

# Auto-detect Edge installation path
def get_edge_path():
    """Find Microsoft Edge executable path."""
    possible_paths = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in possible_paths:
        if Path(path).exists():
            return path
    return None

EDGE_PATH = get_edge_path()

RESEARCH_TIMEOUT_SECONDS = 300

# ── Topic Loader ──────────────────────────────────────────────────────────────

def create_example_config():
    """Create example research_topic.conf file if it doesn't exist."""
    example_topics = [
        "# Research Topics - One per line",
        "# Lines starting with # are comments and will be ignored",
        "# Edit this file to add your own research topics\n",
        "Latest trends in artificial intelligence and machine learning 2025",
        "Cloud computing security best practices for enterprises",
        "Digital transformation strategies in healthcare industry",
        "Cybersecurity threats and defense mechanisms 2025",
        "Remote work technology and collaboration tools comparison",
    ]
    try:
        with open(TOPIC_CONFIG_FILE, 'w', encoding='utf-8') as f:
            f.write('\n'.join(example_topics))
        return True
    except Exception as e:
        log.error(f"Failed to create config file: {e}")
        return False

def load_research_topics() -> list[str]:
    """Load research topics from research_topic.conf file."""
    if not TOPIC_CONFIG_FILE.exists():
        log.warning(f"Config file not found: {TOPIC_CONFIG_FILE}")
        log.info("Creating example research_topic.conf file...")
        create_example_config()
        if not TOPIC_CONFIG_FILE.exists():
            log.error("Failed to create config file.")
            return []
        log.info(f"✅ Created {TOPIC_CONFIG_FILE} with example topics. Please edit it!")
    
    topics = []
    with open(TOPIC_CONFIG_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                topics.append(line)
    
    log.info(f"Loaded {len(topics)} topics from {TOPIC_CONFIG_FILE}")
    return topics

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

# ── Edge Launcher ─────────────────────────────────────────────────────────────

def is_cdp_available() -> bool:
    try:
        urllib.request.urlopen(f"{CDP_URL}/json", timeout=2)
        return True
    except Exception:
        return False


def ensure_edge_with_cdp() -> bool:
    if is_cdp_available():
        log.info("✅ Edge already running with CDP")
        return True

    if not EDGE_PATH:
        log.error("❌ Microsoft Edge not found!")
        log.error("   Please install Microsoft Edge or check the installation path.")
        return False

    log.info("Edge not running with CDP — relaunching...")
    subprocess.run(["taskkill", "/F", "/IM", "msedge.exe", "/T"], capture_output=True)
    time_module.sleep(2)

    subprocess.Popen([
        EDGE_PATH,
        "--remote-debugging-port=9222",
        "--profile-directory=Default",
        "--no-first-run",
        "--no-default-browser-check",
    ])

    log.info("Waiting for Edge CDP to become available...")
    for i in range(15):
        time_module.sleep(1)
        if is_cdp_available():
            log.info("✅ Edge CDP is ready")
            return True
        log.info(f"   Waiting... ({i+1}/15)")

    log.error("Edge did not start in time.")
    return False


def check_needs_login() -> bool:
    try:
        response = urllib.request.urlopen(f"{CDP_URL}/json", timeout=2)
        tabs = json.loads(response.read())
        real_tabs = [
            t for t in tabs
            if t.get("type") == "page"
            and "newtab" not in t.get("url", "")
            and "edge://" not in t.get("url", "")
        ]
        return len(real_tabs) == 0
    except Exception:
        return False


# ── Helpers ───────────────────────────────────────────────────────────────────

async def get_chat_input(page):
    """Find and return the chat input element."""
    for selector in [
        "#m365-chat-editor-target-element",
        "span[contenteditable='true'][role='combobox']",
        "span[contenteditable='true']",
        "div[contenteditable='true']",
        "div[role='textbox']",
        "textarea",
    ]:
        try:
            el = await page.wait_for_selector(selector, timeout=3000)
            if el:
                return el
        except PlaywrightTimeout:
            pass
    return None


async def type_and_submit(page, text: str):
    """Type text into chat input and press Enter."""
    chat_input = await get_chat_input(page)
    if not chat_input:
        log.warning("   Could not find chat input to type into")
        return False

    await chat_input.click()
    await page.wait_for_timeout(400)

    # Clear any existing text first
    await page.keyboard.press("Control+a")
    await page.keyboard.press("Delete")
    await page.wait_for_timeout(200)

    await page.keyboard.type(text, delay=40)
    await page.wait_for_timeout(600)
    await page.keyboard.press("Enter")
    log.info(f"   Typed and submitted: '{text[:60]}'")
    await page.wait_for_timeout(2000)
    return True


async def handle_interactive_prompts(page, timestamp: str,
                                      save_screenshot: bool, poll_count: int):
    """
    Handles the two-step interactive prompts from the Research Agent:

    Step 1 — Report length selector (짧게 / 길게):
              Clicks "짧게" (short, 1-5 pages) automatically.

    Step 2 — Clarifying questions with suggestion buttons:
              Types "Proceed using your best judgement" and submits.

    Returns True if any action was taken.
    """
    action_taken = False

    # ── Step 1: Report length selector ───────────────────────────────────
    # Appears as two toggle buttons for report length (short/long)
    # We always pick the short option for daily automation
    # Multi-language support: Korean (짧게), English (Short), Chinese (短), Japanese (短い)
    try:
        short_button_texts = ['짧게', 'Short', '短', '短い']
        for btn_text in short_button_texts:
            short_btn = await page.query_selector(f"button:has-text('{btn_text}')")
            if short_btn and await short_btn.is_visible():
                log.info(f"📋 Report length selector found — selecting '{btn_text}' (short)")
                await short_btn.click()
                await page.wait_for_timeout(1500)
                if save_screenshot:
                    await page.screenshot(
                        path=str(SCREENSHOT_DIR / f"{timestamp}_length_{poll_count}.png"))
                action_taken = True
                break
    except Exception:
        pass

    # ── Step 2: Suggestion buttons (dynamic text) ─────────────────────────
    # Research Agent shows 2-3 suggestion buttons with context-specific text.
    # We always respond with "Proceed using your best judgement" via the input.
    # Strategy: detect if suggestion buttons are visible, then type our response.
    try:
        # Check if any suggestion-style buttons are present in the chat area
        # These buttons are outside the sidebar and have medium-length text
        has_suggestions = await page.evaluate("""
            () => {
                const buttons = Array.from(document.querySelectorAll('button'));
                // Sidebar/navigation texts to exclude (Korean, English, Chinese, Japanese)
                const sidebarTexts = [
                    // Korean
                    '새 채팅', '라이브러리', '에이전트', '리서치 도구', '분석가',
                    '짧게', '길게', '컴퓨터 사용', '원본', '모든 에이전트',
                    '새 에이전트', '모든 채팅', '전자 필기장', '모든 전자 필기장',
                    // English
                    'New chat', 'Library', 'Agents', 'Research', 'Analyst',
                    'Short', 'Long', 'Computer use', 'Original', 'All agents',
                    'New agent', 'All chats', 'Notebook', 'All notebooks',
                    'Sales', 'Learning Coach', 'Copilot', 'Search', 'Create',
                    'Learn', 'Find', 'Summarize', 'Suggest', 'Auto',
                    // Chinese (Simplified)
                    '新聊天', '库', '代理', '研究', '分析师', '短', '长',
                    '计算机使用', '原始', '所有代理', '新代理', '所有聊天',
                    '笔记本', '所有笔记本', '搜索', '创建', '学习', '查找',
                    // Japanese
                    '新しいチャット', 'ライブラリ', 'エージェント', 'リサーチ',
                    'アナリスト', '短い', '長い', 'コンピュータ使用', 'オリジナル',
                    'すべてのエージェント', '新しいエージェント', 'すべてのチャット',
                    'ノートブック', 'すべてのノートブック', '検索', '作成', '学ぶ'
                ];
                const suggestionBtns = buttons.filter(b => {
                    if (!b.offsetParent) return false;
                    const text = b.innerText.trim();
                    if (text.length < 8 || text.length > 100) return false;
                    if (sidebarTexts.some(s => text.includes(s))) return false;
                    // Must NOT be in the sidebar/nav
                    if (b.closest('nav, [role="navigation"]')) return false;
                    // Must be in the main content area
                    const inMain = b.closest('[class*="canvas"], [class*="chat"], [class*="message"], [class*="content"], main');
                    return inMain !== null;
                });
                return suggestionBtns.map(b => b.innerText.trim());
            }
        """)

        if has_suggestions and len(has_suggestions) > 0:
            log.info(f"💬 Suggestion buttons found: {has_suggestions}")
            log.info("   Responding: 'Proceed using your best judgement'")
            submitted = await type_and_submit(page, "Proceed using your best judgement")
            if submitted:
                if save_screenshot:
                    await page.screenshot(
                        path=str(SCREENSHOT_DIR / f"{timestamp}_proceed_{poll_count}.png"))
                action_taken = True

    except Exception as e:
        log.warning(f"   Suggestion handler error: {e}")

    return action_taken


# ── Core Automation ───────────────────────────────────────────────────────────

async def run_research_session(topic: str, save_screenshot: bool = False):
    SCREENSHOT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log.info(f"Starting research — Topic: {topic}")

    async with async_playwright() as p:

        try:
            browser = await p.chromium.connect_over_cdp(CDP_URL)
            log.info("✅ Connected to Edge via CDP")
        except Exception as e:
            log.error(f"Cannot connect to Edge: {e}")
            return False

        context = browser.contexts[0] if browser.contexts else await browser.new_context()
        page = await context.new_page()
        result = False

        try:
            # ── Navigate ──────────────────────────────────────────────────
            log.info(f"Navigating to {COPILOT_URL}")
            await page.goto(COPILOT_URL, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(4000)

            if save_screenshot:
                await page.screenshot(path=str(SCREENSHOT_DIR / f"{timestamp}_01_loaded.png"))

            # ── Login check ───────────────────────────────────────────────
            current_url = page.url
            log.info(f"Current URL: {current_url}")
            if "login" in current_url.lower() or "signin" in current_url.lower():
                log.error("Not logged in! Log into M365 in Edge, then re-run.")
                await page.close()
                return False

            # ── Click Research Agent ──────────────────────────────────────
            log.info("Looking for Research Agent...")
            # Multi-language selectors: Korean, English, Chinese, Japanese
            for selector in [
                "button[value*='dr_work']",  # Universal selector
                "button[aria-label*='리서치']",  # Korean
                "button[aria-label*='Research']",  # English
                "button[aria-label*='研究']",  # Chinese
                "button[aria-label*='リサーチ']",  # Japanese
            ]:
                try:
                    el = await page.wait_for_selector(selector, timeout=4000)
                    if el:
                        log.info(f"✅ Found Research Agent: {selector}")
                        await el.click()
                        await page.wait_for_timeout(2000)
                        break
                except PlaywrightTimeout:
                    pass
            if save_screenshot:
                await page.screenshot(
                    path=str(SCREENSHOT_DIR / f"{timestamp}_02_agent.png"))

            # ── Find chat input ───────────────────────────────────────────
            chat_input = await get_chat_input(page)
            if not chat_input:
                log.error("❌ Could not find chat input.")
                if save_screenshot:
                    await page.screenshot(path=str(SCREENSHOT_DIR / f"{timestamp}_ERROR_no_input.png"))
                await page.close()
                return False
            log.info("✅ Found chat input")

            # ── Submit initial research prompt ────────────────────────────
            research_prompt = build_research_prompt(topic)
            log.info(f"Submitting: {research_prompt[:80]}...")

            await chat_input.click()
            await page.wait_for_timeout(400)
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(200)
            await chat_input.click()
            await page.wait_for_timeout(200)
            await page.keyboard.type(research_prompt, delay=30)
            await page.wait_for_timeout(600)

            if save_screenshot:
                await page.screenshot(path=str(SCREENSHOT_DIR / f"{timestamp}_03_typed.png"))

            await page.keyboard.press("Enter")
            log.info("✅ Prompt submitted!")

            if save_screenshot:
                await page.screenshot(path=str(SCREENSHOT_DIR / f"{timestamp}_04_submitted.png"))

            # ── Wait for full completion ──────────────────────────────────
            response_received = await wait_for_response(
                page, timestamp=timestamp,
                save_screenshot=save_screenshot,
                timeout=RESEARCH_TIMEOUT_SECONDS
            )

            if save_screenshot:
                await page.screenshot(path=str(SCREENSHOT_DIR / f"{timestamp}_05_final.png"))

            if response_received:
                log.info("✅ Research completed successfully!")
                log.info(f"Proof: screenshots/{timestamp}_05_final.png")
            else:
                log.warning("⚠️  Timed out — check Edge window for results.")

            await page.wait_for_timeout(3000)
            result = True

        except Exception as e:
            log.error(f"Unexpected error: {e}")
            try:
                if save_screenshot:
                    await page.screenshot(path=str(SCREENSHOT_DIR / f"{timestamp}_ERROR.png"))
            except Exception:
                pass
            result = False

    return result


# ── Response Waiter ───────────────────────────────────────────────────────────

async def wait_for_response(page, timestamp: str, save_screenshot: bool,
                             timeout: int = 300) -> bool:
    """
    Polls until Research Agent completes.
    Handles interactive prompts automatically:
      - Report length selector (짧게/길게) → clicks 짧게
      - Clarifying questions with suggestions → types "Proceed using your best judgement"
    Completion detected when page text stabilizes for 3 consecutive polls.
    """
    log.info(f"Waiting up to {timeout}s (polls every 5s)...")
    deadline = asyncio.get_event_loop().time() + timeout
    await page.wait_for_timeout(4000)

    last_text_length = 0
    stable_count = 0
    min_stable_polls = 3
    poll_count = 0

    while asyncio.get_event_loop().time() < deadline:
        poll_count += 1
        remaining = int(deadline - asyncio.get_event_loop().time())

        # ── Handle interactive prompts ────────────────────────────────────
        action_taken = await handle_interactive_prompts(
            page, timestamp, save_screenshot, poll_count)
        if action_taken:
            # Reset stability counter — agent started working again
            stable_count = 0
            last_text_length = 0
            await page.wait_for_timeout(3000)
            continue

        # ── Measure page text for completion detection ────────────────────
        try:
            page_text = await page.evaluate("document.body.innerText")
            current_length = len(page_text)

            # Multi-language loading indicators
            loading_phrases = [
                # Korean
                "항목을 정리하는 중", "검색 중", "분석 중", "웹 검색 중",
                # English
                "Searching the web", "Analyzing", "researching", "Searching",
                "Generating", "Processing", "Working",
                # Chinese (Simplified)
                "搜索网络", "分析中", "研究中", "搜索中", "生成中", "处理中",
                # Japanese
                "ウェブ検索中", "分析中", "研究中", "検索中", "生成中", "処理中",
            ]
            is_loading = any(phrase in page_text for phrase in loading_phrases)

            if is_loading:
                stable_count = 0
                log.info(f"   Working... {current_length} chars ({remaining}s left)")
            elif current_length > 500:
                delta = abs(current_length - last_text_length)
                if delta < 50:
                    stable_count += 1
                    log.info(f"   Stable {stable_count}/{min_stable_polls} "
                             f"len={current_length} ({remaining}s left)")
                    if stable_count >= min_stable_polls:
                        log.info("✅ Text stabilized — research complete!")
                        return True
                else:
                    stable_count = 0
                    log.info(f"   Growing {last_text_length}→{current_length} ({remaining}s left)")

            last_text_length = current_length

        except Exception as e:
            log.warning(f"   Poll error: {e}")

        await page.wait_for_timeout(5000)

    log.warning(f"Timed out after {timeout}s.")
    return False


def build_research_prompt(topic: str) -> str:
    return (
        f"Please research the following topic and provide a comprehensive analysis: {topic}. "
        f"Include: key findings, market trends, competitive landscape, and strategic implications "
        f"for enterprise security teams. Cite sources where possible."
    )


# ── Scheduler ─────────────────────────────────────────────────────────────────

def schedule_daily(run_time: str = "09:00"):
    log.info(f"Scheduler started — runs daily at {run_time}. Ctrl+C to stop.")
    research_topics = load_research_topics()
    if not research_topics:
        log.error("❌ No topics loaded. Please edit research_topic.conf file.")
        log.error("   Add one research topic per line, then run again.")
        return
    
    while True:
        now = datetime.now().strftime("%H:%M")
        if now == run_time:
            topic = random.choice(research_topics)
            log.info(f"Scheduled run — Topic: {topic}")
            asyncio.run(run_research_session(topic, save_screenshot=False))
            time_module.sleep(61)
        time_module.sleep(30)


# ── Entry Point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="M365 Copilot Research Agent Automation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  python copilot_research.py                         # Run once now
  python copilot_research.py --topic "custom text"   # Specific topic
  python copilot_research.py --schedule              # Daily at 09:00
  python copilot_research.py --schedule --time 08:30 # Daily at 08:30
  python copilot_research.py --debug                 # Run with screenshots
        """
    )
    parser.add_argument("--schedule", action="store_true", help="Run as daily scheduler")
    parser.add_argument("--time", default="09:00", help="Schedule time HH:MM (default: 09:00)")
    parser.add_argument("--topic", default=None, help="Specific research topic")
    parser.add_argument("--debug", action="store_true", help="Enable screenshot capture")
    args = parser.parse_args()

    research_topics = load_research_topics()
    if not research_topics:
        log.error("❌ No topics loaded. Please edit research_topic.conf file.")
        log.error("   Add one research topic per line, then run again.")
        return

    edge_ready = ensure_edge_with_cdp()
    if not edge_ready:
        log.error("Could not start Edge with CDP. Exiting.")
        return

    if check_needs_login():
        log.warning("=" * 60)
        log.warning("Edge just launched — please log into M365 Copilot.")
        log.warning("1. Go to: https://m365.cloud.microsoft/chat")
        log.warning("2. Sign in with your Microsoft 365 account")
        log.warning("3. Make sure you can access the Research Agent")
        log.warning("=" * 60)
        input("\n>>> Press ENTER after logging into M365: ")

    if args.schedule:
        schedule_daily(run_time=args.time)
    else:
        topic = args.topic if args.topic else random.choice(research_topics)
        log.info(f"Today's topic: {topic}")
        success = asyncio.run(run_research_session(topic, save_screenshot=args.debug))
        if success:
            if args.debug:
                log.info("✅ Done! Check screenshots/ for proof.")
            else:
                log.info("✅ Done!")
        else:
            if args.debug:
                log.error("❌ Failed — check screenshots/ to see what went wrong.")
            else:
                log.error("❌ Failed.")


if __name__ == "__main__":
    main()