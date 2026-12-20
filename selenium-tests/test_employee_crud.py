import uuid
import os
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC


SELENIUM_URL = os.getenv("SELENIUM_URL", "http://127.0.0.1:4444")
APP_URL = os.getenv("APP_URL", "http://host.docker.internal/employees")

Path("selenium-tests/screenshots").mkdir(parents=True, exist_ok=True)

driver = None
created_email = None

try:
    print("\n========== SELENIUM CRUD TEST STARTED ==========\n")

    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Remote(
        command_executor=SELENIUM_URL,
        options=options
    )

    wait = WebDriverWait(driver, 20)
    driver.set_page_load_timeout(30)

    # TEST 1: Open Dashboard
    driver.get(APP_URL)

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//h2[normalize-space()='Employee Directory']")
        )
    )

    assert "Dashboard" in driver.title
    print("PASS 1: Dashboard opened successfully")

    # Generate unique test employee
    unique_id = uuid.uuid4().hex[:8]
    created_email = f"selenium.{unique_id}@example.com"

    employee_name = f"Selenium Employee {unique_id}"
    updated_name = f"Updated Employee {unique_id}"

    # TEST 2: Open Add Employee form
    driver.find_element(
        By.XPATH,
        "//a[contains(normalize-space(), 'Add Employee')]"
    ).click()

    wait.until(
        EC.visibility_of_element_located((By.ID, "name"))
    )

    print("PASS 2: Add Employee form opened")

    # TEST 3: Create Employee
    driver.find_element(By.ID, "name").send_keys(employee_name)
    driver.find_element(By.ID, "email").send_keys(created_email)

    Select(
        driver.find_element(By.ID, "department")
    ).select_by_visible_text("Engineering")

    driver.find_element(By.ID, "position").send_keys(
        "Software Test Engineer"
    )

    driver.find_element(By.ID, "salary").clear()
    driver.find_element(By.ID, "salary").send_keys("75000")

    Select(
        driver.find_element(By.ID, "status")
    ).select_by_visible_text("Active")

    driver.find_element(
        By.XPATH,
        "//button[@type='submit' and normalize-space()='Save Employee']"
    ).click()

    wait.until(
        EC.url_to_be(APP_URL)
    )

    # Locate the newly created employee row
    row_xpath = (
        f"//tr[.//td[contains(normalize-space(), '{created_email}')]]"
    )

    employee_row = wait.until(
        EC.visibility_of_element_located((By.XPATH, row_xpath))
    )

    assert employee_name in employee_row.text
    assert "Engineering" in employee_row.text
    assert "Software Test Engineer" in employee_row.text

    print("PASS 3: Employee created and details verified")

    # TEST 4: Edit Employee
    employee_row.find_element(
        By.XPATH,
        ".//a[normalize-space()='Edit']"
    ).click()

    wait.until(
        EC.visibility_of_element_located((By.ID, "name"))
    )

    name_field = driver.find_element(By.ID, "name")
    name_field.clear()
    name_field.send_keys(updated_name)

    position_field = driver.find_element(By.ID, "position")
    position_field.clear()
    position_field.send_keys("Senior Automation Engineer")

    salary_field = driver.find_element(By.ID, "salary")
    salary_field.clear()
    salary_field.send_keys("95000")

    driver.find_element(
        By.XPATH,
        "//button[@type='submit' and normalize-space()='Update Employee']"
    ).click()

    wait.until(EC.url_to_be(APP_URL))

    employee_row = wait.until(
        EC.visibility_of_element_located((By.XPATH, row_xpath))
    )

    assert updated_name in employee_row.text
    assert "Senior Automation Engineer" in employee_row.text
    assert "95,000.00" in employee_row.text

    print("PASS 4: Employee updated and changes verified")

    # TEST 5: Delete Employee
    employee_row = driver.find_element(By.XPATH, row_xpath)

    employee_row.find_element(
        By.XPATH,
        ".//button[normalize-space()='Delete']"
    ).click()

    alert = wait.until(EC.alert_is_present())
    assert "Delete this employee?" in alert.text
    alert.accept()

    wait.until(
        EC.invisibility_of_element_located((By.XPATH, row_xpath))
    )

    print("PASS 5: Employee deleted and removal verified")

    driver.save_screenshot(
        "selenium-tests/screenshots/crud-test-passed.png"
    )

    print("\n========== ALL 5 TESTS PASSED ==========")
    print("Employee tested:", created_email)
    print("Create: PASS")
    print("Read: PASS")
    print("Update: PASS")
    print("Delete: PASS")
    print("========================================\n")

except Exception as error:
    print("\n========== CRUD TEST FAILED ==========")
    print("Error:", str(error))

    if driver:
        driver.save_screenshot(
            "selenium-tests/screenshots/crud-test-failed.png"
        )

    raise

finally:
    if driver:
        driver.quit()
