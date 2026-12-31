from datetime import datetime, date
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional
from config import config
from config_tagid import config_tagid
import hashlib
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
import linecache
import sys
import re

# error handling
def PrintException():
    exc_type, exc_obj, tb = sys.exc_info()
    f = tb.tb_frame
    lineno = tb.tb_lineno
    filename = f.f_code.co_filename
    linecache.checkcache(filename)
    line = linecache.getline(filename, lineno, f.f_globals)
    print('EXCEPTION IN ({}, LINE {} "{}"): {}'.format(filename, lineno, line.strip(), exc_obj))


# get orderID from pi
def get_order_id(pi_number):
    text = get_pi(pi_number)
    if text == "":
        return ""

    sb = []
    for i in range(len(text) - 1):
        if (text[i].isalpha() and text[i + 1].isdigit()) or (text[i].isdigit() and text[i + 1].isalpha()):
            sb.append(text[i])
            sb.append(" ")
        else:
            sb.append(text[i])

    sb.append(text[-1])
    allfields = ''.join(sb).split(' ')
    order_id = allfields[-1]
    if "_RP" in order_id:
        order_id = order_id.replace("_RP", "")
    return order_id

def get_pi(pi_number):
    pi = ""
    pattern = r'\b\d{1,2}[A-Z]{3}\d+\b'
    parts = pi_number.split('_')
    for part in parts:
        match = re.search(pattern, part)
        if match:
            pi = match.group()
    return pi

# update login status at software users table
def update_login_status(username):
    sql = f"""UPDATE software_users SET current_status='LOG IN' WHERE username='{username}' AND user_status = 'ACTIVE'"""
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def get_portal_data(orderID):
    conn = None
    try:
        params = config_tagid()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        sql = f"""SELECT printer_code, printer_date FROM orders WHERE id='{orderID}'"""
        cur.execute(sql)
        # print("The number details =: ", cur.rowcount)
        row = cur.fetchone()
        if row is not None:
            res = {'printer_code': row[0], 'printer_date': row[1]}
        cur.close()
        return res
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def update_portal_printing(pi_number):
    printingDate = datetime.now().strftime("%Y-%m-%d")  
    if '_SAMPLE' not in pi_number or '_EXT' not in pi_number:
        orderID = get_order_id(pi_number)
        sql = f"""UPDATE orders SET status_id='7' WHERE id='{orderID}' AND status_id='6'"""
        conn = None
        updated_rows = 0
        try:
                params = config_tagid()
                conn = psycopg2.connect(**params)
                cur = conn.cursor()
                cur.execute(sql)
                updated_rows = cur.rowcount
                conn.commit()
                cur.close()
        except (Exception, psycopg2.DatabaseError) as error:
                PrintException()
                print(error)
        finally:
                if conn is not None:
                    conn.close()
    else:
        pass

# def allocate_portal_printing(pi_number, printingCode):
#     printingDate = datetime.now().strftime("%Y-%m-%d")  
#     if '_SAMPLE' not in pi_number or '_EXT' not in pi_number:
#         orderID = get_order_id(pi_number)
#         data = get_portal_data(orderID)
#         if data is not None:
#             if data.get('printer_code') is None:
#                 sql = f"""UPDATE orders SET printer_code='{printingCode}', printer_date='{printingDate}', status_id='6' WHERE id='{orderID}' AND status_id='5'"""
#                 conn = None
#                 updated_rows = 0
#                 try:
#                     params = config_tagid()
#                     conn = psycopg2.connect(**params)
#                     cur = conn.cursor()
#                     cur.execute(sql)
#                     updated_rows = cur.rowcount
#                     conn.commit()
#                     cur.close()
#                 except (Exception, psycopg2.DatabaseError) as error:
#                     PrintException()
#                     print(error)
#                 finally:
#                     if conn is not None:
#                         conn.close()
#         else:
#             pass


def allocate_portal_printing(pi_number, printingCode):
    printingDate = datetime.now().strftime("%Y-%m-%d")  
    if '_SAMPLE' not in pi_number or '_EXT' not in pi_number:
        orderID = get_order_id(pi_number)
        sql = f"""UPDATE orders SET printer_code='{printingCode}', printer_date='{printingDate}', status_id='6' WHERE id='{orderID}' AND status_id='5' AND printer_code ISNULL AND printer_date ISNULL"""
        conn = None
        updated_rows = 0
        try:
                    params = config_tagid()
                    conn = psycopg2.connect(**params)
                    cur = conn.cursor()
                    cur.execute(sql)
                    updated_rows = cur.rowcount
                    conn.commit()
                    cur.close()
        except (Exception, psycopg2.DatabaseError) as error:
                    PrintException()
                    print(error)
        finally:
                    if conn is not None:
                        conn.close()
    else:
        pass

def update_local_start(pi_number, factory_location=None):
    current_date = datetime.now().strftime("%Y-%m-%d")     
    orderID = get_order_id(pi_number)       
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            loc_cond = f" AND factory_location = '{factory_location}'"
    sql = f"""UPDATE order_date_tracker SET printing_start_date='{current_date}', qc_start_date='{current_date}' WHERE order_id='{orderID}' AND printing_start_date ISNULL{loc_cond}"""
    # print(sql)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def update_local_completed(pi_number, factory_location=None):
    current_date = datetime.now().strftime("%Y-%m-%d")   
    orderID = get_order_id(pi_number)        
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            loc_cond = f" AND factory_location = '{factory_location}'"
    sql = f"""UPDATE order_date_tracker SET printing_done_date='{current_date}', qc_done_date='{current_date}' WHERE order_id='{orderID}'{loc_cond}""" 
    # print(sql)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def save_log(software, logType, logData):
    sql = f"""INSERT INTO public.logs(software, type, details, event_time) VALUES ('{software}', '{logType}', '{logData}', current_timestamp)"""
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        print(error)
    finally:
        if conn is not None:
            conn.close()
