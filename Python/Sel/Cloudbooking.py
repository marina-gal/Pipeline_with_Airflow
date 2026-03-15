from selenium import webdriver
from selenium.webdriver.common.by import By

edge_options = webdriver.EdgeOptions()
edge_options.add_experimental_option("detach", True)

driver = webdriver.Edge(options=edge_options)

driver.get('https://dhl.cloudbooking.com/SSO/Login.aspx')

element = driver.find_element(By.ID, 'txtEmail')
element.send_keys('marina.rodrigo@dhl.com')

login = driver.find_element(By.ID, 'butLogin')
login.click()


