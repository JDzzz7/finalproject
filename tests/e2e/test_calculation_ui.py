from uuid import uuid4

import pytest
import requests
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e

@pytest.fixture
def logged_in_page(page, fastapi_server):
    """Register a unique test user and log in through the UI."""
    base_url = fastapi_server.rstrip("/")
    username = f"test_{uuid4().hex[:10]}"
    password = "SecurePass123!"

    user_data = {
        "username": username,
        "email": f"{username}@example.com",
        "first_name": "Test",
        "last_name": "User",
        "password": password,
        "confirm_password": password
    }

    response = requests.post(
        f"{base_url}/auth/register",
        json=user_data
    )

    assert response.status_code == 201, response.text

    page.goto(f"{base_url}/login")
    page.locator("#username").fill(username)
    page.locator("#password").fill(password)
    page.locator("#loginForm button[type='submit']").click()

    expect(page).to_have_url(f"{base_url}/dashboard")

    return page


def create_calculation(page):
    """Create an addition calculation through the UI."""
    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("10, 20")

    page.locator(
        "#calculationForm button[type='submit']"
    ).click()

    row = page.locator("#calculationsTable tr").filter(
        has_text="10, 20"
    )

    expect(row).to_be_visible(timeout=10000)
    expect(
        row.locator("td").filter(has_text="30")
    ).to_be_visible()

    return row


def test_add_calculation(logged_in_page):
    """Verify a calculation can be created successfully."""
    create_calculation(logged_in_page)


def test_browse_calculations(logged_in_page):
    """Verify saved calculations appear on the dashboard."""
    page = logged_in_page

    create_calculation(page)
    page.reload()

    row = page.locator("#calculationsTable tr").filter(
        has_text="10, 20"
    )

    expect(row).to_be_visible(timeout=10000)
    expect(
        row.locator("td").filter(has_text="30")
    ).to_be_visible()


def test_read_calculation(logged_in_page):
    """Verify the details of a specific calculation."""
    page = logged_in_page
    row = create_calculation(page)

    row.locator("a[href*='/dashboard/view/']").click()

    expect(
        page.locator("#calculationCard")
    ).to_be_visible(timeout=10000)

    expect(
        page.locator("#calcDetails")
    ).to_contain_text("10, 20")

    expect(
        page.locator("#calculationVisual")
    ).to_contain_text("30")


def test_edit_calculation(logged_in_page):
    """Verify a calculation can be updated and saved."""
    page = logged_in_page
    row = create_calculation(page)

    row.locator("a[href*='/dashboard/edit/']").click()

    expect(
        page.locator("#editCard")
    ).to_be_visible(timeout=10000)

    page.locator("#calcInputs").fill("20, 30")

    page.locator(
        "#editCalculationForm button[type='submit']"
    ).click()

    expect(
        page.locator("#calculationCard")
    ).to_be_visible(timeout=10000)

    expect(
        page.locator("#calcDetails")
    ).to_contain_text("20, 30")

    expect(
        page.locator("#calculationVisual")
    ).to_contain_text("50")

    # Verify the updated calculation persists.
    page.reload()

    expect(
        page.locator("#calcDetails")
    ).to_contain_text("20, 30")

    expect(
        page.locator("#calculationVisual")
    ).to_contain_text("50")


def test_delete_calculation(logged_in_page):
    """Verify a calculation can be deleted successfully."""
    page = logged_in_page
    row = create_calculation(page)

    page.once("dialog", lambda dialog: dialog.accept())

    row.locator(".delete-calc").click()

    expect(row).to_have_count(0, timeout=10000)

    # Verify the calculation remains deleted.
    page.reload()

    expect(
        page.locator("#calculationsTable")
    ).to_contain_text(
        "No calculations found",
        timeout=10000
    )

@pytest.mark.parametrize("invalid_inputs", [
    "abc, xyz",
    "10",
    "10, abc"
])
def test_invalid_calculation_inputs(logged_in_page, invalid_inputs):
    """Verify insufficient valid operands are rejected."""
    page = logged_in_page

    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill(invalid_inputs)

    page.locator(
        "#calculationForm button[type='submit']"
    ).click()

    expect(
        page.locator("#errorMessage")
    ).to_contain_text("valid numbers")

    expect(
        page.locator("#calculationsTable")
    ).to_contain_text("No calculations found")


def test_division_by_zero(logged_in_page):
    """Verify division by zero is rejected."""
    page = logged_in_page

    page.locator("#calcType").select_option("division")
    page.locator("#calcInputs").fill("10, 0")

    page.locator(
        "#calculationForm button[type='submit']"
    ).click()

    expect(
        page.locator("#errorMessage")
    ).to_be_visible()

    expect(
        page.locator("#calculationsTable")
    ).to_contain_text("No calculations found")


def test_unauthorized_dashboard_access(page, fastapi_server):
    """Verify unauthenticated users cannot access the dashboard."""
    base_url = fastapi_server.rstrip("/")

    page.goto(f"{base_url}/dashboard")

    expect(page).to_have_url(f"{base_url}/login")


def test_unauthorized_calculation_access(page, fastapi_server):
    """Verify unauthenticated users cannot view calculations."""
    base_url = fastapi_server.rstrip("/")
    calc_id = uuid4()

    page.goto(f"{base_url}/dashboard/view/{calc_id}")

    expect(page).to_have_url(f"{base_url}/login")


def test_calculation_not_found(logged_in_page, fastapi_server):
    """Verify a nonexistent calculation returns HTTP 404."""
    page = logged_in_page
    base_url = fastapi_server.rstrip("/")
    calc_id = uuid4()

    with page.expect_response(
        lambda response:
        response.url.endswith(f"/calculations/{calc_id}")
        and response.request.method == "GET"
    ) as response_info:
        page.goto(f"{base_url}/dashboard/view/{calc_id}")

    assert response_info.value.status == 404

    expect(
        page.locator("#errorState")
    ).to_be_visible()

    expect(
        page.locator("#errorState")
    ).to_contain_text("Calculation Not Found")

@pytest.mark.parametrize(
    "operation, inputs, result, symbol, updated_inputs, updated_result",
    [
        ("exponentiation", "2, 3", "8", "^", "3, 4", "81"),
        ("modulus", "10, 3", "1", "%", "20, 6", "2"),
    ]
)
def test_advanced_calculation_ui_bread(
    logged_in_page, operation, inputs, result,
    symbol, updated_inputs, updated_result
):
    """Verify complete BREAD functionality for advanced operations."""
    page = logged_in_page
    dashboard_url = page.url

    # Add
    page.locator("#calcType").select_option(operation)
    page.locator("#calcInputs").fill(inputs)

    page.locator(
        "#calculationForm button[type='submit']"
    ).click()

    row = page.locator("#calculationsTable tr").filter(
        has_text=inputs
    )

    expect(row).to_be_visible(timeout=10000)
    expect(
        row.get_by_role("cell", name=result, exact=True)
    ).to_be_visible()

    # Browse
    page.reload()
    expect(row).to_be_visible(timeout=10000)

    # Read
    row.locator("a[href*='/dashboard/view/']").click()

    expect(page.locator("#calculationCard")).to_be_visible()
    expect(page.locator("#calcDetails")).to_contain_text(inputs)
    expect(page.locator("#calculationVisual")).to_contain_text(result)
    expect(page.locator("#calculationVisual")).to_contain_text(symbol)

    # Edit
    page.goto(dashboard_url)
    expect(row).to_be_visible(timeout=10000)

    row.locator("a[href*='/dashboard/edit/']").click()

    expect(page.locator("#editCard")).to_be_visible()

    page.locator("#calcInputs").fill(updated_inputs)

    page.locator(
        "#editCalculationForm button[type='submit']"
    ).click()

    expect(page.locator("#calculationCard")).to_be_visible(
        timeout=10000
    )
    expect(page.locator("#calcDetails")).to_contain_text(
        updated_inputs
    )
    expect(page.locator("#calculationVisual")).to_contain_text(
        updated_result
    )

    # Verify persistence
    page.reload()

    expect(page.locator("#calcDetails")).to_contain_text(
        updated_inputs
    )
    expect(page.locator("#calculationVisual")).to_contain_text(
        updated_result
    )

    # Delete
    page.goto(dashboard_url)

    updated_row = page.locator("#calculationsTable tr").filter(
        has_text=updated_inputs
    )

    expect(updated_row).to_be_visible(timeout=10000)

    page.once("dialog", lambda dialog: dialog.accept())
    updated_row.locator(".delete-calc").click()

    expect(updated_row).to_have_count(0, timeout=10000)

    page.reload()

    expect(page.locator("#calculationsTable")).to_contain_text(
        "No calculations found",
        timeout=10000
    )

@pytest.mark.parametrize(
    "operation, inputs",
    [
        ("exponentiation", "0, -1"),
        ("exponentiation", "-2, 0.5"),
        ("exponentiation", "10, 1000"),
        ("exponentiation", "2, 3, 4"),
        ("modulus", "10, 0"),
        ("modulus", "10, 3, 2"),
        ("modulus", "10, abc"),
    ]
)
def test_advanced_calculation_ui_invalid(
    logged_in_page, operation, inputs
):
    """Verify invalid advanced calculations are rejected."""
    page = logged_in_page

    page.locator("#calcType").select_option(operation)
    page.locator("#calcInputs").fill(inputs)

    page.locator(
        "#calculationForm button[type='submit']"
    ).click()

    expect(page.locator("#errorMessage")).to_be_visible()

    expect(page.locator("#calculationsTable")).to_contain_text(
        "No calculations found"
    )