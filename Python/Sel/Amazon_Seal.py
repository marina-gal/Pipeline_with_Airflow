from selenium import webdriver
from selenium.webdriver.common.by import By

# Keep Firefox browser open after program finishes
options = webdriver.FirefoxOptions()

# Create and confifure the Edge webdriver
driver = webdriver.Firefox(options=options)

# Navigate the url
driver.get("https://www.amazon.com/-/es/MerryXD-Chubby-Blob-Seal-Pillow/dp/B082413MWQ/ref=hw_26_a_dag_d_8c41?pf_rd_p=94c1091f-47a6-4a2b-981b-e8e3a613122f&pf_rd_r=NV8147TQ0CVJKTZ3SN5W&sr=1-17-3c02f6dc-0865-46b1-9bcd-8d635dc0f0a7&th=1")

# By CLASS_NAME
price_dollar = driver.find_element(By.CLASS_NAME, value="a-price-symbol")
price = driver.find_element(By.CLASS_NAME, value="a-price-whole")
price_cents = driver.find_element(By.CLASS_NAME, value="a-price-fraction")

# By CSS_SELECTOR
rating = driver.find_element(By.CSS_SELECTOR, "span.a-size-small.a-color-base")
#rating1 = driver.find_element(By.CSS_SELECTOR, "#averageCustomerReviews span.a-size-small.a-color-base")

# By ID
product_title = driver.find_element(By.ID, value="productTitle")
reviews = driver.find_element(By.ID, "acrCustomerReviewText")

print(f"My interesting product is entitled : {product_title.text}")
print(f"The price of the product is: {price.text}.{price_cents.text} {price_dollar.text}")
print(f"It has a rating of: {rating.text} stars with more than {reviews.text} reviews")
