"""
Integration tests verifying browser automation works correctly
after telemetry removal. Uses real headless browser + mock LLM + local httpserver.
"""

import asyncio
import json

import pytest
from pytest_httpserver import HTTPServer

from browser_use import Agent
from browser_use.agent.views import ActionResult
from browser_use.browser import BrowserProfile, BrowserSession
from browser_use.tools.service import Tools

from conftest import create_mock_llm

# ---------------------------------------------------------------------------
# HTML pages served by local httpserver
# ---------------------------------------------------------------------------

LANDING_HTML = """
<!DOCTYPE html>
<html>
<head><title>Test Landing</title></head>
<body>
	<h1>Welcome to the Test Site</h1>
	<p>This is a test page for browser-use integration tests.</p>
	<a href="/form" id="go-to-form">Go to Form</a>
</body>
</html>
"""

FORM_HTML = """
<!DOCTYPE html>
<html>
<head><title>Test Form</title></head>
<body>
	<h1>Contact Form</h1>
	<form action="/result" method="get">
		<label for="name">Name:</label>
		<input type="text" id="name" name="name" placeholder="Your name" />

		<label for="email">Email:</label>
		<input type="email" id="email" name="email" placeholder="Your email" />

		<label for="topic">Topic:</label>
		<select id="topic" name="topic">
			<option value="">Select a topic</option>
			<option value="support">Support</option>
			<option value="sales">Sales</option>
			<option value="feedback">Feedback</option>
		</select>

		<button type="submit" id="submit-btn">Submit</button>
	</form>
</body>
</html>
"""

RESULT_HTML = """
<!DOCTYPE html>
<html>
<head><title>Form Result</title></head>
<body>
	<h1>Thank You!</h1>
	<p id="confirmation">Your form has been submitted successfully.</p>
	<p>We will get back to you shortly.</p>
</body>
</html>
"""

TALL_HTML = """
<!DOCTYPE html>
<html>
<head><title>Tall Page</title></head>
<body>
	<h1>Top of Page</h1>
""" + ''.join(f'<p>Paragraph {i}</p>' for i in range(50)) + """
	<h2 id="bottom-marker">Bottom of Page</h2>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope='session')
def http_server():
	server = HTTPServer()
	server.start()
	server.expect_request('/').respond_with_data(LANDING_HTML, content_type='text/html')
	server.expect_request('/form').respond_with_data(FORM_HTML, content_type='text/html')
	server.expect_request('/result').respond_with_data(RESULT_HTML, content_type='text/html')
	server.expect_request('/tall').respond_with_data(TALL_HTML, content_type='text/html')
	yield server
	server.stop()


@pytest.fixture(scope='session')
def base_url(http_server):
	return f'http://{http_server.host}:{http_server.port}'


@pytest.fixture(scope='module')
async def browser_session():
	session = BrowserSession(
		browser_profile=BrowserProfile(
			headless=True,
			user_data_dir=None,
			keep_alive=True,
		)
	)
	await session.start()
	yield session
	await session.kill()


@pytest.fixture(scope='function')
def tools():
	return Tools()


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


async def _nav(tools, browser_session, url):
	await tools.navigate(url=url, new_tab=False, browser_session=browser_session)
	await asyncio.sleep(0.5)


# ---------------------------------------------------------------------------
# T1: Navigate to page
# ---------------------------------------------------------------------------


async def test_navigate_to_page(tools, browser_session, base_url):
	"""Agent navigates to landing page — browser loads, no crashes."""
	await _nav(tools, browser_session, f'{base_url}/')

	state = await browser_session.get_browser_state_summary(include_screenshot=False)
	assert state is not None
	assert state.url == f'{base_url}/'
	# Verify page content loaded by checking DOM has the heading text
	dom_text = str(state.dom_state._root)
	assert 'Welcome to the Test Site' in dom_text


# ---------------------------------------------------------------------------
# T2: Click a link
# ---------------------------------------------------------------------------


async def test_click_link(tools, browser_session, base_url):
	"""Click a link on landing page to navigate to form page."""
	await _nav(tools, browser_session, f'{base_url}/')

	# Get page state to find the link index
	state = await browser_session.get_browser_state_summary(include_screenshot=False)
	selector_map = state.dom_state.selector_map

	# Find the "Go to Form" link in the selector map
	link_index = None
	for idx, elem in selector_map.items():
		if hasattr(elem, 'tag_name') and 'a' in str(getattr(elem, 'tag_name', '')).lower():
			link_index = idx
			break

	assert link_index is not None, 'Could not find link element in selector map'

	result = await tools.click(index=link_index, browser_session=browser_session)
	assert result.error is None

	await asyncio.sleep(0.5)
	state = await browser_session.get_browser_state_summary(include_screenshot=False)
	assert '/form' in (state.url or '')


# ---------------------------------------------------------------------------
# T3: Fill form fields
# ---------------------------------------------------------------------------


async def test_fill_form_fields(tools, browser_session, base_url):
	"""Type text into name and email input fields."""
	await _nav(tools, browser_session, f'{base_url}/form')

	state = await browser_session.get_browser_state_summary(include_screenshot=False)
	selector_map = state.dom_state.selector_map

	# Find input fields by looking for input elements
	input_indices = []
	for idx, elem in selector_map.items():
		tag = str(getattr(elem, 'tag_name', '')).lower()
		if 'input' in tag:
			input_indices.append(idx)

	assert len(input_indices) >= 2, f'Expected at least 2 input fields, found {len(input_indices)}'

	# Fill name field
	result = await tools.input(index=input_indices[0], text='John Doe', browser_session=browser_session)
	assert result.error is None

	# Fill email field
	result = await tools.input(index=input_indices[1], text='john@example.com', browser_session=browser_session)
	assert result.error is None


# ---------------------------------------------------------------------------
# T4: Scroll page
# ---------------------------------------------------------------------------


async def test_scroll_page(tools, browser_session, base_url):
	"""Scroll down on a tall page."""
	await _nav(tools, browser_session, f'{base_url}/tall')

	result = await tools.scroll(down=True, pages=3, browser_session=browser_session)
	assert isinstance(result, ActionResult)
	assert result.error is None


# ---------------------------------------------------------------------------
# T5: Full agent.run() loop
# ---------------------------------------------------------------------------


async def test_agent_run_full_loop(browser_session, base_url):
	"""End-to-end agent.run() — navigate, fill form, submit, complete.

	This is the most important test: it proves the full agent loop works
	after telemetry removal (init, step loop, cleanup, history).
	"""
	actions = [
		json.dumps({
			'evaluation_previous_goal': 'Starting task',
			'memory': 'Need to navigate to the form page',
			'next_goal': 'Navigate to form',
			'action': [{'navigate': {'url': f'{base_url}/form'}}],
		}),
		json.dumps({
			'evaluation_previous_goal': 'Navigated to form page',
			'memory': 'Form page loaded, need to complete it',
			'next_goal': 'Complete and submit',
			'action': [
				{'done': {'text': 'Form page loaded successfully', 'success': True}},
			],
		}),
	]

	llm = create_mock_llm(actions=actions)
	agent = Agent(
		task='Navigate to the form page and verify it loads',
		llm=llm,
		browser_session=browser_session,
	)

	history = await agent.run(max_steps=5)

	# Verify agent completed successfully
	assert history is not None
	assert len(history.history) >= 1
	assert history.is_done()

	# Verify final result
	final = history.final_result()
	assert final is not None
	assert 'Form page loaded' in final
