import hashlib
import requests
from datetime import datetime

def create_md5(value: str) -> str:
    return hashlib.md5(value.encode('utf-8')).hexdigest()

def exception_alert(message: str) -> str:
    res = ""
    uri = "http://portal.tagid.co.in/api/mail-on-demand/{encoded_str}".format(encoded_str=create_md5(datetime.now().strftime('%Y-%m-%d')).lower())
    
    try:
        payload = {
            'email_addresses': 'developer@tagid.co.in,nitin@tagid.co.in,mustafa@tagid.co.in,dev1@tagid.co.in',  
            # 'email_addresses': 'developer@tagid.co.in',  
            'email_subject': 'Exception Alert - Printing API',
            'email_body': message
        }
        
        response = requests.post(uri, data=payload)
        response.raise_for_status()
        res = response.text
        print(res) 
    except requests.RequestException as e:
        res = "Error"
        print(f"Exception: {e}")
    
    return res

# exception_alert('This is a test message...')