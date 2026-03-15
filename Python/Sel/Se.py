#import selenium
from selenium import webdriver
from selenium.webdriver.common.by import By

# Choosing the browser
driver = webdriver.Edge()
edge_options = webdriver.EdgeOptions()
edge_options.add_experimental_option("detach", True)
# Navigate to the url
driver.get("https://www.python.org/")

# Get elements available with the tag 'p'
event_times = driver.find_elements(By.CSS_SELECTOR, value=".event-widget time")

#for time in event_times:
    #print(time.text)

event_names = driver.find_elements(By.CSS_SELECTOR, value=".event-widget li a")

#for name in event_names:
    #print(name.text)

events={}

for n in range(len(event_times)):
    events[n] = {
    "time" : event_times[n].text,
    "name" : event_names[n].text,
}
print(events)

