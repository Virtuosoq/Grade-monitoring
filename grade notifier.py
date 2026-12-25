#Jordan Lei
#23/08/23
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from time import sleep
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import gspread
import os
from dotenv import load_dotenv

#set up sensitive information
load_dotenv()
EMAIL_SENDER = os.getenv("email_sender")
EMAIL_PASSWORD = os.getenv("email_password")
EMAIL_RECEIVER = os.getenv("email_receiver")
SCHOOL_USERNAME = os.getenv("username")
SCHOOL_PASSWORD = os.getenv("password")



###SHEETS

sa = gspread.service_account(filename = "/Users/Jordan Lei/VSCODE/Teachassist grade notifier/teachassist-data.json") #activate service account
sheet = sa.open("Teachassist") #open the spreadsheet
wks = sheet.worksheet("SEMESTER 1") #worksheet
x, y = 2,2



###EMAIL 
#connect to the servers
smtp_server = 'smtp.gmail.com'
smtp_port = 587

#info
email_sender = EMAIL_SENDER
email_password = EMAIL_PASSWORD
email_receiver = EMAIL_RECEIVER
subject = "Teachassist Grade Change"


####LOGIN

#info
username = SCHOOL_USERNAME
password = SCHOOL_PASSWORD
url_login = "https://ta.yrdsb.ca/yrdsb/"
url_marks = "https://ta.yrdsb.ca/live/students/listReports.php?student_id=204762"

#chrome emulator
driver = webdriver.Chrome()

#opens link
driver.get(url_login)

#insert info
driver.find_element(By.NAME, "username").send_keys(username)
driver.find_element(By.NAME, "password").send_keys(password)
driver.find_element(By.NAME, "submit").click()
sleep(1) #buffer time


####SCRAPER

#url
initial_html = driver.page_source

#copies html and converts it to readable language
initial_soup = BeautifulSoup(initial_html, "html.parser")

#scraping 
initial_table = initial_soup.find_all("table") #finds all the tables
table_rows = (initial_table[1]).find_all("tr") #finds the table rows

##INPUTING DATA INTO SHEETS
noc = 5 #number of courses

#inputing courses
for course in range(noc):
    #wks.update = using A2 or letter + number cords
    #wks.update_cell = using number cords -> y,x
    #extracts all the course info from the row and inserts it into the table
    if wks.cell(y,1).value is None: #checks if cell is empty by going through all the y values in the sheet
        wks.update_cell(y, 1, (table_rows[course+1].text).split()[0] + " " + (table_rows[course+1].text).split()[1] + " " + (table_rows[course+1].text).split()[2])
    y += 1
y = 2

#inputing marks
check = True #variable to check if cell if empty

# not needed if there is already a mark because it takes up space on the gSHEET
'''
while check == True:
    if wks.cell(y, x).value is None: #checks if cell is empty
        for mark in range(noc):
            table_columns = (table_rows[mark+1]).find_all("td") #finds the table columns within the table rows
            wks.update_cell(y, x, (table_columns[2].text)) #input the mark
            wks.format("B6:Z2", {"wrapStrategy": "WRAP"}) #formats it so the value clips through the sheet 
            y += 1
            mark += 1
            check = False
    else:
        x += 1
'''

y = 2
check = True

### CHECKS FOR CHANGES
roundcheck = 0
while True:
    print("roundcheck:", str(roundcheck))
    roundcheck+= 1
    #variables
    current_mark = 0
    check = True

    #refreshes page
    driver.get(url_marks)
    
    current_html = driver.page_source #gets the current code
    current_soup = BeautifulSoup(current_html, "html.parser")

    #finds the current info
    current_table = current_soup.find_all("table") #finds all the tables
    current_table_rows = (current_table[1]).find_all("tr") #finds the table rows
    
    #ARRAY OF THE DATA TO USE TO COMPARE
    #lists
    array = list([])
    recent_marks = list(([],[],[],[],[],)) #creates a list of all the recent marks - empty for now

    all_values = wks.get_all_values() #gets all data from sheet
    for rows in all_values: #iterates through all the values in the sheet
        array.append(rows) #creates an array with all the values from the gsheet

    del array[0] #removes [courses and marks] from the array

    go_back = 0
    for num in range(noc): #putting the most recent mark into a list to be comapred
        check = True
        while check == True: 
            if array[num][(-1)-go_back] == '': #checks if the value is nothing
                go_back += 1 #use to go down the list to find a value that is not nothing by going backwards in the sheet
            else:
                recent_marks[num] = array[num][(-1)-go_back] #replaces recnt_mark items to the last element of array AKA the most recent mark
                check = False
        num += 1
        go_back = 0
    check = True

    #checks if you are logged out
    if driver.current_url != url_marks:
        #re-inserts login data
        driver.find_element(By.NAME, "username").send_keys(username)
        driver.find_element(By.NAME, "password").send_keys(password)
        driver.find_element(By.NAME, "submit").click()
        
    else:
        #goes through each mark
        for current_mark in range(noc):
            
            current_table_columns = (current_table_rows[current_mark + 1]).find_all("td") #finds the table columns within the table rows
            print(current_table_columns[2].text)

            #checks for the changes
            if (current_table_columns[2].text.strip()) != (recent_marks[current_mark]).strip(): # 0 = is equal to the past mark of the course
                #inputs data into spreadsheet
                x = 2
                check = True
                while check == True: ###SOMTHING HERE IS WRONG
                    if (wks.cell(y, x).value) is None: #checks if cell is empty
                        wks.update_cell(y, x, (current_table_columns[2].text)) #updates the cell to the current mark
                        wks.format("B6:Z2", {"wrapStrategy": "WRAP"}) #formats it so the value wraps through the sheet
                        wks.format("A10:Z2", {'textFormat': {"fontSize": 11}})
                        check = False
                    else:
                        x += 1
                #email body
                body = "" #makes sure theres an empty body in the email before the new one gets added
                body += """
    <html>
    <body>
    <p>Hi,

    <p>There was a grade change in <b>{fcourse}</b>. It went from <b>{fgrade1}</b> to <b>{fgrade2}</b>.

    <p>Thanks,<br>
    <b>TeachAssist Bot</b><br>
    <span style = "color: DodgerBlue;">Created by Virtuoso</span><br>
    https://ta.yrdsb.ca/yrdsb/
    </p>
    </body>
    </html>
    """.format(fcourse = str(wks.cell(y, 1).value), fgrade1 = str(wks.cell(y, x-1).value).strip(), fgrade2 = str(current_table_columns[2].text).strip())
                #.strip() removes the tailing and whitespace

                #variables for the email info
                message = MIMEMultipart() #creates a new message box
                message['From'] = email_sender
                message['To'] = email_receiver
                message['Subject'] = subject

                # Attach the body to the email
                message.attach(MIMEText(body, 'html'))
                print("change")
                
                
        
                try:
                    # Establish a connection to the SMTP server
                    server = smtplib.SMTP(smtp_server, smtp_port)
                    server.starttls()  # Encrypt the connection
                    server.login(email_sender, email_password)  # Log in to your email account

                    # Send the email
                    server.sendmail(email_sender, email_receiver, message.as_string())

                    # Close the connection
                    server.quit()
                    print("Email sent successfully!")
                except Exception as e:
                    print("Error sending email:", e)
                #'''
                y += 1

            else:
                y += 1
                print("no change")
            current_mark += 1


    y = 2
    x = 2
    sleep (120) #so it doesnt break the website, refresh rate


