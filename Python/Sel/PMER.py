from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import os
URL = "https://otmgtm-test-dhlsctcoe.otmgtm.eu-frankfurt-1.ocs.oraclecloud.com/GC3/glog.webserver.home.HomeServlet?ojr=maincontent"
edge_options = webdriver.EdgeOptions()
edge_options.add_experimental_option("detach", True)  # mantener Edge abierto al terminar [3](https://software-testing-tutorials-automation.com/2025/03/edge-driver-download-for-selenium.html)
edge_options.add_argument("--start-maximized")
driver = webdriver.Edge(options=edge_options)
wait = WebDriverWait(driver, 60)  # OTM + SSO puede tardar
def click_with_fallback(element):
    """Click normal + fallback JS si hay overlays/intercept."""
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
    try:
        element.click()
    except Exception:
        driver.execute_script("arguments[0].click();", element)
def wait_click(locator, timeout=60):
    """Espera a que un elemento sea clicable y lo clica."""
    el = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(locator))  # visible + enabled [1](https://www.toolify.ai/ai-news/streamline-selenium-automation-with-selenium-manager-460-703962)
    click_with_fallback(el)
    return el
driver.get(URL)
# STEP 1: DHL Single Sign On
btn = wait_click((
    By.XPATH,
    "//button[.//text()[contains(., 'DHL Single Sign On')] or contains(., 'DHL Single Sign On')]"
))
# STEP 2: Click en tile "Business Process Automation"
# (Primero intentamos por ID estable; si no aparece, por title)
try:
    bpa_tile = wait_click((By.ID, "label16"), timeout=60)
    print("✅ Click en tile 'Business Process Automation' (ID label16).")
except TimeoutException:
    bpa_tile = wait_click((By.CSS_SELECTOR, "[title='Business Process Automation']"), timeout=60)
# STEP 3: Click en "Integration" dentro del panel/árbol
# Según tu captura: <span title="Integration">Integration</span>
try:
    integration = wait_click((By.XPATH, "//span[@title='Integration']"), timeout=60)
except TimeoutException:
    # Plan B: por texto visible, por si cambia el HTML
    integration = wait_click((By.XPATH, "//*[normalize-space(.)='Integration']"), timeout=30)
    print("✅ Click en 'Integration' (por texto).")
print("➡️ URL actual:", driver.current_url)
# STEP 4: Click en "Integration Manager"
# Primero intentamos por title (si existe), y si no por texto.
try:
    wait_click((By.XPATH, "//span[@title='Integration Manager']"), timeout=60)
except TimeoutException:
    wait_click((By.XPATH, "//*[normalize-space(.)='Integration Manager']"), timeout=30)
print("➡️ URL actual:", driver.current_url)

# ====== STEP 5: Subir CSV (Elegir archivo) + Upload ======
CSV_PATH = r"C:\Users\joc4v1\OneDrive - DPDHL\Documents\PMER\1_EXCHANGE_RATE_BY_DATE.csv"
file_input = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
file_input.send_keys(CSV_PATH)
driver.find_element(By.ID, "file").submit()