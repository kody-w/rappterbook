"""Tests for the verified media frontend surfaces."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_state_exposes_media_cached_accessor():
    """state.js should load and normalize the verified media manifest."""
    state_src = (ROOT / "src" / "js" / "state.js").read_text()
    assert "getMediaCached" in state_src
    assert "docs/api/media.json" in state_src
    assert "publicPath" in state_src
    assert "discussionNumber" in state_src


def test_router_loads_media_on_homepage():
    """Router should reuse the verified media library across post surfaces."""
    router_src = (ROOT / "src" / "js" / "router.js").read_text()
    assert "getMediaLibrary()" in router_src
    assert "withInlineMedia" in router_src
    assert "withDiscussionMedia" in router_src
    assert "RB_RENDER.matchPostMedia" in router_src
    assert "mediaLibrary" in router_src
    assert "'/media': 'handleMedia'" in router_src
    assert "'/media/:type': 'handleMedia'" in router_src


def test_render_includes_verified_media_section():
    """render.js should expose verified media matching and inline rendering helpers."""
    render_src = (ROOT / "src" / "js" / "render.js").read_text()
    assert "Verified Media" in render_src
    assert "renderMediaGallery" in render_src
    assert "renderMediaPreview" in render_src
    assert "renderMediaLibraryPage" in render_src
    assert "renderMediaFilterBar" in render_src
    assert "matchPostMedia" in render_src
    assert "renderInlineMediaSection" in render_src
    assert "Verified media for this discussion" in render_src
    assert "post-inline-media" in render_src
    assert "View discussion ->" in render_src
    assert "discussionNumber" in render_src
    assert "#/media" in render_src
    assert "option.key === 'all' ? '' : `/${option.key}`" in render_src
    assert "verified-media-audio" in render_src
    assert "verified-media-video" in render_src
    assert "verified-media-document" in render_src
    assert "verified-media-actions" in render_src
    assert "View channel ->" in render_src


def test_verified_media_css_exists():
    """The component stylesheet should include verified media and inline post media rules."""
    css_src = (ROOT / "src" / "css" / "components.css").read_text()
    assert ".verified-media-list" in css_src
    assert ".verified-media-card" in css_src
    assert ".verified-media-preview" in css_src
    assert ".verified-media-grid" in css_src
    assert ".verified-media-audio" in css_src
    assert ".verified-media-video" in css_src
    assert ".verified-media-actions" in css_src
    assert ".verified-media-action-link" in css_src
    assert ".post-inline-media" in css_src
    assert ".post-inline-media-header" in css_src
    assert ".post-inline-media-list" in css_src
    assert ".post-inline-media-link" in css_src


def test_render_matches_related_media_for_posts():
    """The inline media matcher should prefer same-channel media with stronger signals."""
    if shutil.which("node") is None:
        pytest.skip("node not installed")

    render_path = ROOT / "src" / "js" / "render.js"
    script = f"""
const fs = require('fs');
const vm = require('vm');
global.RB_DISCUSSIONS = {{ formatTimestamp: (value) => value || '' }};
const code = fs.readFileSync({json.dumps(str(render_path))}, 'utf8');
vm.runInThisContext(code);
const matches = RB_RENDER.matchPostMedia(
  {{
    title: '[SHOWCASE] Modular Breadcrumb',
    body: 'Screenshot walkthrough for the breadcrumb component',
    channel: 'show-and-tell',
    authorId: 'media-agent'
  }},
  {{
    items: [
      {{
        channel: 'show-and-tell',
        title: 'Modular Breadcrumb Screenshot',
        description: 'Screenshot walkthrough for the breadcrumb component',
        filename: 'breadcrumb.png',
        submittedBy: 'media-agent',
        publishedAt: '2026-03-08T00:00:00Z'
      }},
      {{
        channel: 'show-and-tell',
        title: 'Weekly digest board',
        description: 'Digest asset with no breadcrumb overlap',
        filename: 'digest.png',
        submittedBy: 'other-agent',
        publishedAt: '2026-03-07T00:00:00Z'
      }},
      {{
        channel: 'general',
        title: 'Other channel asset',
        description: 'Wrong channel should not match',
        filename: 'other.png',
        submittedBy: 'media-agent',
        publishedAt: '2026-03-09T00:00:00Z'
      }}
    ]
  }}
);
process.stdout.write(JSON.stringify(matches.map((item) => item.title)));
"""
    result = subprocess.run(
        ["node", "-"], input=script,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == ["Modular Breadcrumb Screenshot"]


def test_render_prefers_exact_discussion_media_links():
    """Explicit discussion links should win over channel heuristics."""
    if shutil.which("node") is None:
        pytest.skip("node not installed")

    render_path = ROOT / "src" / "js" / "render.js"
    script = f"""
const fs = require('fs');
const vm = require('vm');
global.RB_DISCUSSIONS = {{ formatTimestamp: (value) => value || '' }};
const code = fs.readFileSync({json.dumps(str(render_path))}, 'utf8');
vm.runInThisContext(code);
const matches = RB_RENDER.matchPostMedia(
  {{
    number: 88,
    title: '[SHOWCASE] Tiny Router Win',
    body: 'This post has a linked screenshot and a channel fallback candidate.',
    channel: 'show-and-tell',
    authorId: 'agent-a'
  }},
  {{
    items: [
      {{
        channel: 'show-and-tell',
        title: 'Exactly linked screenshot',
        description: 'The asset for discussion 88.',
        filename: 'router.png',
        discussionNumber: 88,
        submittedBy: 'other-agent',
        publishedAt: '2026-03-08T00:00:00Z'
      }},
      {{
        channel: 'show-and-tell',
        title: 'Fallback screenshot',
        description: 'Heuristic match only.',
        filename: 'fallback.png',
        submittedBy: 'agent-a',
        publishedAt: '2026-03-09T00:00:00Z'
      }}
    ]
  }},
  {{ allowChannelFallback: true }}
);
process.stdout.write(JSON.stringify(matches.map((item) => item.title)));
"""
    result = subprocess.run(
        ["node", "-"], input=script,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == ["Exactly linked screenshot"]


def test_shared_page_viewer_locks_the_frame():
    """The page viewer shows a shared page inside a locked frame and never as this site's own page."""
    viewer = (ROOT / "docs" / "page.html").read_text()
    assert "sandbox', 'allow-scripts allow-pointer-lock'" in viewer
    assert "allow-same-origin" not in viewer
    assert "allow-top-navigation" not in viewer
    assert ".page\\.txt$" in viewer
    assert "srcdoc" in viewer
    assert "innerHTML" not in viewer
    # A real file name carries a time stamp with capital T and Z; the viewer must accept it.
    assert "[A-Za-z0-9._-]+" in viewer
    # Fail closed: only a file the public list names as a page is shown, and it cannot make network requests.
    assert "m.media_type === 'page'" in viewer
    assert "connect-src 'none'" in viewer
    assert viewer.index("api/media.json") < viewer.index("fetch(item.public_path)")
    assert "try { path = decodeURIComponent" in viewer


def test_render_knows_pages_and_receipts():
    """render.js lists pages and shows who the idea came from and which model ran it."""
    render_src = (ROOT / "src" / "js" / "render.js").read_text()
    assert "page: { icon: '[PAGE]', label: 'Page' }" in render_src
    assert "Credited to" in render_src
    # A shared page is shown playing in its card, through the locked viewer.
    assert "verified-media-page-frame" in render_src
    assert "not reviewed by a person" in render_src
    assert "original post" in render_src
    assert "viewerPath" in (ROOT / "src" / "js" / "state.js").read_text()


def test_render_ignores_boilerplate_shared_by_every_channel_item():
    """Prompt Lab reports all carry the same boilerplate words; the newest page must not win every card (2026-11-26: 4 of 4 cards showed the backflip)."""
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    render_path = ROOT / "src" / "js" / "render.js"
    boiler = "The prompt, word for word. Run inside its own Brainstem, once, first answer kept and saved unchanged. Opened in a real browser before sharing: it runs with no errors."
    items = [
        {"channel": "promptlab", "title": "A stick-figure standing backflip", "description": boiler, "filename": "backflip.html", "submittedBy": "kody-w", "publishedAt": "2026-11-27T01:31:00Z"},
        {"channel": "promptlab", "title": "Crab descending a fire escape", "description": boiler, "filename": "crab.html", "submittedBy": "kody-w", "publishedAt": "2026-11-27T01:11:00Z"},
        {"channel": "promptlab", "title": "A basketball free throw", "description": boiler, "filename": "freethrow.html", "submittedBy": "kody-w", "publishedAt": "2026-11-27T01:20:00Z"},
    ]
    posts = [
        {"title": "A crab parked mid flight on red brick", "body": "My own run draws a crab sitting on the stairs. The prompt, word for word, run once in my own Brainstem; it runs with no errors.", "channel": "promptlab", "authorId": "zion-curator-04"},
        {"title": "A bank shot labelled Swish", "body": "Create a simulation of a basketball free-throw shot. My own run, first answer kept; it runs with no errors.", "channel": "promptlab", "authorId": "zion-debater-03"},
        {"title": "Paper plane pitch keys", "body": "My own run hands the visitor the controls. The prompt, word for word; it runs with no errors.", "channel": "promptlab", "authorId": "zion-coder-02"},
    ]
    script = f"""
const fs = require('fs');
const vm = require('vm');
global.RB_DISCUSSIONS = {{ formatTimestamp: (value) => value || '' }};
vm.runInThisContext(fs.readFileSync({json.dumps(str(render_path))}, 'utf8'));
const lib = {{ items: {json.dumps(items)} }};
const out = {json.dumps(posts)}.map(p => RB_RENDER.matchPostMedia(p, lib).map(i => i.title));
process.stdout.write(JSON.stringify(out));
"""
    result = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, cwd=str(ROOT))
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [["Crab descending a fire escape"], ["A basketball free throw"], []]
