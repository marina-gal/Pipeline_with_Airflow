from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import os
import glob
import time

# --- Configuración ---
URL = "https://otmgtm-test-dhlsctcoe.otmgtm.eu-frankfurt-1.ocs.oraclecloud.com/GC3/glog.webserver.home.HomeServlet?ojr=maincontent"

# Ruta al CSV que quieres subir
CSV_PATH = r"C:\Users\joc4v1\OneDrive - DPDHL\Documents\PMER\1_EXCHANGE_RATE_BY_DATE.csv"


def find_csv(path_or_file):
    """Devuelve una ruta a CSV válida si existe, o None."""
    p = os.path.expanduser(path_or_file)
    if os.path.isfile(p) and p.lower().endswith('.csv'):
        return os.path.abspath(p)
    if os.path.isdir(p):
        csvs = glob.glob(os.path.join(p, '*.csv'))
        if csvs:
            csvs.sort(key=os.path.getmtime, reverse=True)
            return os.path.abspath(csvs[0])
    # buscar en padres hasta 2 niveles
    cur = p
    for _ in range(2):
        cur = os.path.dirname(cur)
        if not cur:
            break
        csvs = glob.glob(os.path.join(cur, '*.csv'))
        if csvs:
            csvs.sort(key=os.path.getmtime, reverse=True)
            return os.path.abspath(csvs[0])
    return None


def prepare_driver():
    opts = webdriver.EdgeOptions()
    opts.add_experimental_option('detach', True)
    opts.add_argument('--start-maximized')
    return webdriver.Edge(options=opts)


def click_with_fallback(driver, el):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
    try:
        el.click()
    except Exception:
        driver.execute_script("arguments[0].click();", el)


def wait_click(driver, locator, timeout=60):
    el = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(locator))
    click_with_fallback(driver, el)
    return el


def upload_csv(driver, csv_path):
    """Envía csv_path al input[type=file] de la página y trata de confirmar el submit."""
    wait = WebDriverWait(driver, 30)
    try:
        file_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']")))
    except TimeoutException:
        print('❌ No se encontró input[type=file] en la página (timeout).')
        return False

    print('📤 Enviando CSV ->', csv_path)
    file_input.send_keys(csv_path)

    # Intentar clicar botón submit si existe
    candidates = [
        (By.CSS_SELECTOR, "button[type='submit']"),
        (By.CSS_SELECTOR, "input[type='submit']"),
        (By.XPATH, "//button[contains(., 'Upload') or contains(., 'Subir') or contains(., 'Enviar') ]"),
    ]
    for sel in candidates:
        try:
            btn = driver.find_element(*sel)
            try:
                click_with_fallback(driver, btn)
            except Exception:
                try:
                    btn.click()
                except Exception:
                    driver.execute_script("arguments[0].click();", btn)
            print('✅ Pulsado botón submit')
            return True
        except Exception:
            continue

    # Fallback: enviar ENTER al input
    try:
        file_input.send_keys(Keys.RETURN)
        print('✅ Enviado RETURN al input file (fallback)')
        return True
    except Exception as e:
        print('❌ No se pudo confirmar envío automáticamente:', e)
        return False


def main():
    csv = find_csv(CSV_PATH)
    if not csv:
        print('❌ No se encontró el CSV en CSV_PATH ni en carpetas padres.')
        return

    driver = prepare_driver()
    driver.get(URL)

    # Aquí puedes mantener tu lógica de navegación/SSO antes del upload
    time.sleep(3)

    ok = upload_csv(driver, csv)
    if ok:
        print('✅ Proceso de envío iniciado.')
    else:
        print('❌ Falló el proceso de envío.')


if __name__ == '__main__':
    main()
