from fastapi import FastAPI, Depends, HTTPException, File, UploadFile, status 
from typing import List 
import uvicorn
from datetime import datetime, date
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
from config import config
import hashlib
import psycopg2
from psycopg2.extras import RealDictCursor
import jwt
import shutil
import linecache
from mail import exception_alert
import sys
import time
import re
import requests
import os
import pandas as pd
import json

# import aiopg
import asyncio

from func import update_login_status, update_local_completed, update_local_start, update_portal_printing, allocate_portal_printing, save_log, logOut_func, check_order_confirmed,check_isdeleted,check_isdeleted_inorderdate,check_isHold,check_isHold_order_date_tracker,get_order_id,Get_fg_code,allocated_count,get_local_order_qty,get_local_details_qty
from update_func import get_distinct_ean, get_pi_details_1, get_pi_details_2, get_pi_details_3, getQtyCheck, update_orders_tbl, update_details_tbl, get_distinct_status
from update_func import get_distinct_eanno, update_order_status, update_order_status_failed, getPINumbers, determine_shift, get_details_count
from update_func import update_machine, update_not_allocated, update_order_tbl_epc, get_orders_count, update_order_status_plclssim, update_machine_plclssim,Get_Batch_Qty, Update_Prouduction_For_plclssim
from SB_Walmart import update_order_status_sb_walmart, update_machine_sb_walmart, update_orders_tbl_sb_walmart, update_details_tbl_sb_walmart, get_distinct_status_with_ean, getQtyCheck_SB_Walmart, revert_orders_status_sb_walmart

SOFTWARE = "PRINTING API"
VERSION = '1.2.12'
VERSION_CODE = 1

SECRET_KEY = "a19d3f2f73ce21b64719f8e06422be6cb1c060cc684acfb02c887de0c9258d83"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = None

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI(title='Printing_API')

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# error handling
def PrintException():
    exc_type, exc_obj, tb = sys.exc_info()
    f = tb.tb_frame
    lineno = tb.tb_lineno
    filename = f.f_code.co_filename
    linecache.checkcache(filename)
    line = linecache.getline(filename, lineno, f.f_globals)
    print('EXCEPTION IN ({}, LINE {} "{}"): {}'.format(filename, lineno, line.strip(), exc_obj))


# required dictionaries        
# brand_dict = {'2': 'Tata Trent', '3': 'Style Union', '4': 'Crimsoune Club', '6': 'Hindustan Pencil', '7': 'Big Hello', '8': 'Blazo', '9': 'Navneet', '10': 'Welspun', '13': 'Alok', '17': 'Trident', '18': 'BHG'}
# brand_prefix_dict = {'2': 'TT', '3': 'SU', '4': 'CC', '6': 'HP', '7': 'BH', '8': 'BL', '9': 'NV', '10': 'WEL', '13': 'ALOK', '17': 'TRI', '18': 'BHG'}
brand_dict = {'Tata Trent': 'TT', 'Style Union': 'SU', 'Crimsoune Club': 'CC', 'Hindustan Pencil': 'HP', 'Big Hello': 'BH', 'Blazo': 'BL', 'Navneet': 'NV', 
              'Welspun': 'WEL', 'Alok': 'ALOK', 'Trident': 'TRI', 'BHG': 'BHG', 'Zecode': 'ZE', 'Ozarck': 'CP_OZ', 'Bramha': 'CP_BRAHMA', 'Avia': 'CP_AV', 
              'Metro': 'ME', 'Go Colors': 'GC', 'IHOME': 'IH','Creative Garments':'CG','Focus Prints':'FP','Snitch':'SN','Sheridan':'SH','Manaca':'MN','CP_LABEL':'CL', 'Rare Rabbit':'RR','Retailer Reliance Trends':'RL','Hartex':'HT','Zeel':'ZL','The Bear House':'BR','Tiny Girl':'TG','Technosport':'TS','Max Fashions':'MF','Aramya':'AR'}

orders_Dict = {'TT': 'tbltatatagidorder', 'SU': 'styleu_tagit_orders', 'CC': 'tbl_crimson_tagid_order', 'BL': 'tbl_blazo_tagid_order', 'ME': 'tbl_metro_tagid_order',
               'NV': 'tbl_navneet_tagid_order', 'WEL': 'welspun_tagid_orders', 'HP': 'tbl_hindustan_pencil_tagid_order', 'BHG': 'tbl_bhg_tagid_order', 
                'ALOK': 'tbl_alok_tagid_order', 'TRI': 'trident_tagid_orders', 'BH': 'tbl_bighello_tagid_order', 'CP_AV': 'tbl_continuity_printer_tagid_order', 
                'CP_BRAHMA': 'tbl_continuity_printer_tagid_order', 'CP_OZ': 'tbl_continuity_printer_tagid_order', 'ZE': 'tbl_zecode_tagid_order',
                'GC': 'tbl_go_green_tagid_order', 'IH': 'tbl_ihome_tagid_order','CG':'tbl_creative_garments_tagid_order', 'FP': 'tbl_focus_prints_tagid_order','SN':'tbl_snitch_tagid_order','SH':'tbl_sheridan_tagid_order','MN':'tbl_manaca_tagid_order','CL':'tbl_continuity_label_tagid_order','RR':'tbl_rare_rabbit_tagid_order','RL':'tbl_reliance_tagid_order','HT':'tbl_hartex_tagid_order','ZL':'tbl_zeel_tagid_order','BR':'tbl_bear_house_tagid_order','TG':'tbl_tiny_girl_tagid_order','TS':'tbl_technosport_tagid_order','MF':'tbl_maxfashions_tagid_order','AR':'tbl_aramya_tagid_order'}

orders_Details_Dict = {'CC': 'tbl_crimson_tagid_order_details', 'TT': 'tbltatatagidorderdetails', 'SU': 'styleu_ean_details_mas', 'ME': 'tbl_metro_tagid_order_details',
                'BH': 'tbl_bighello_tagid_order_details', 'WEL': 'welspun_tagid_orders_details', 'TRI': 'trident_tagid_orders_details', 'ALOK': 'tbl_alok_tagid_order_details', 
                'HP': 'tbl_hindustan_pencil_tagid_order_details', 'BL': 'tbl_blazo_tagid_order_details', 'NV': 'tbl_navneet_tagid_order_details', 
                'BHG': 'tbl_bhg_tagid_order_details', 'ZE': 'tbl_zecode_tagid_order_details', 'CP_AV': 'tbl_continuity_printer_tagid_order_details', 
                'CP_BRAHMA': 'tbl_continuity_printer_tagid_order_details', 'CP_OZ': 'tbl_continuity_printer_tagid_order_details',
                'GC': 'tbl_go_green_tagid_order_details', 'IH': 'tbl_ihome_tagid_order_details','CG':'tbl_creative_garments_tagid_order_details','FP':'tbl_focus_prints_tagid_order_details','SN':'tbl_snitch_tagid_order_details','SH':'tbl_sheridan_tagid_order_details','MN':'tbl_manaca_tagid_order_details','CL':'tbl_continuity_label_tagid_order_details','RR':'tbl_rare_rabbit_tagid_order_details','RL':'tbl_reliance_tagid_order_details','HT':'tbl_hartex_tagid_order_details','ZL':'tbl_zeel_tagid_order_details','BR':'tbl_bear_house_tagid_order_details','TG':'tbl_tiny_girl_tagid_order_details','TS':'tbl_technosport_tagid_order_details','MF':'tbl_maxfashions_tagid_order_details','AR':'tbl_aramya_tagid_order_details'}

brand_prefix_dict = {'2': 'TT', '3': 'SU', '4': 'CC', '5': 'SILA', '6': 'HP', '7': 'BH', '8': 'BL', '9': 'NV', '10': 'WEL', '13': 'ALOK', '14': 'CP_AV', 
                        '15': 'CP_BRAHMA', '16': 'CP_OZ', '17': 'TRI', '18': 'BHG', '19': 'ME', '20': 'ZE', '21':'GC', '22':'IH','23':'CG','25':'FP','24':'SN','27':'SH','28':'MN','26':'CL','29':'RR','30':'RL','31':'HT','32':'ZL','33':'BR','34':'TG','35':'TS','36':'MF','38':'AR'}

brand_folderNames = {'TT': 'TATA', 'SU': 'Style Union', 'CC': 'Crimson Club', 'BH': 'Big Hello', 'BL': 'BLAZO', 'ALOK': 'ALOK-INDUSTRIES', 'BHG': 'BHG', 
                     'HP': 'HINDUSTAN PENCIL', 'NV': 'NAVNEET', 'TRI': 'TRIDENT', 'WEL': 'WELSPUN', 'ZE': 'ZECODE', 'SILA': 'SILA', 'CP_AV': 'AVIA', 'CP_BRAHMA': 'BRAHMA', 
                     'CP_OZ': 'OZARCK', 'ME': 'METRO', 'GC': 'Go Colours', 'IH': 'IHome','CG':'Creative Garments','FP':'Focus Prints','SN':'Snitch','SH':'Sheridan','MN':'MANACA','CP_LABEL':'Continuity Label','RR': 'Rare Rabbit','RL':'Retailer Reliance Trends','HT':'Hartex','ZL':'Zeel','BR':'Bear House','TG':'Tiny Girl','TS':'Technosport','MF':'Max Fashions','AR':'Aramya'}

mths_dict = {'JAN': 'January', 'FEB': 'Febuary', 'MAR': 'March', 'APR': 'April', 'MAY': 'May', 'JUN': 'June', 'JUL': 'July', 'AUG': 'August', 'SEP': 'Sepember', 'OCT': 'October', 'NOV': 'November', 'DEC': 'December'}

# api for login
class User(BaseModel):
    username: str
    password: str
    user_role: str
    user_info: str 
    user_firstname: str 
    user_lastname: str 
    user_contact: str
    factory_location: Optional[str] = None

class Access(BaseModel):
    about_access: bool
    contacts_access: bool
class FGCodeRequest(BaseModel):
    pi_number: str
    order_id: str
    ean_number: str
    purchorder: str
    fg_code: str
    start_qty: int
    end_qty: int
    production_qty: int
    po_tot_qty: int
    machine: Optional[str] = None
    operator: Optional[str] = None  
 
def verify_password(plain_password, hashed_password):
    # print(hashlib.md5(plain_password.encode()).hexdigest(), hashed_password)
    return hashlib.md5(plain_password.encode()).hexdigest() == hashed_password

@app.post("/register")
async def register_user(user: User):
    try:
        hashed_password = hashlib.md5(user.password.encode()).hexdigest()
        sql = f"""INSERT INTO software_users (username, password, user_role, user_info, user_firstname, user_lastname, user_contact, user_status, factory_location) VALUES ('{user.username}', '{hashed_password}', '{user.user_role}', '{user.user_info}', '{user.user_firstname}', '{user.user_lastname}', '{ user.user_contact}', 'ACTIVE', '{ user.factory_location}')"""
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
            return {"message": "User created successfully!!!"}
        except (Exception, psycopg2.DatabaseError) as error:
            PrintException()
            print(error)
        finally:
            if conn is not None:
                conn.close()
    except:
        PrintException()
        raise HTTPException(status_code=404, detail="User already exist!!!")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    today = datetime.today()
    log_in_time = today.strftime("%Y-%m-%d %H:%M:%S")
    try:
        sql = f"""SELECT username, user_role, user_info, user_firstname, user_lastname, user_contact, current_status, password, factory_location FROM software_users WHERE username='{form_data.username}' AND user_status = 'ACTIVE'"""
        conn = None
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        user = {"username": row[0], "user_role": row[1], "user_info": str(row[2]), "user_firstname": row[3], "user_lastname": row[4], "user_contact": row[5], "current_status": row[6], "password": row[7], "factory_location": str(row[8]) if len(row) > 8 and row[8] is not None and str(row[8]).strip() != '' else "Head Office"}
        # print('user: ',  user.get('username'), user.get('password'))
        cur.close()
    except:
        PrintException()
        raise HTTPException(status_code=404, detail="Error Occurred while logging in!!!")
    finally:
        if conn is not None:
            conn.close()

    if not user or not verify_password(form_data.password, user.get('password')):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    if user.get('user_info') not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
        # print(user.get('user_info'), user.get('current_status'))
        if str(user.get('current_status'))=='LOG IN':
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Error: You are already logged in. Please log out first before attempting to log in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        elif user.get('current_status')!='LOG IN':
            username=user.get('username')
            LOG_DETAILS = f'{username} logged in at {log_in_time}'
            await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
            await asyncio.to_thread(update_login_status, form_data.username)
            
    elif user.get('current_status')!='LOG IN':
        username=user.get('username')
        LOG_DETAILS = f'{username} logged in at {log_in_time}'
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS,)
        await asyncio.to_thread(update_login_status, form_data.username)
        
    access_token = create_access_token(data={"sub": form_data.username})
    return {"access_token": access_token, "token_type": "bearer", "username": form_data.username, "user_role": user.get('user_role'), "user_info": str(user.get('user_info')), "user_firstname": user.get('user_firstname'), "user_lastname": user.get('user_lastname'), "user_contact": user.get('user_contact'), "current_status": user.get('current_status'), "factory_location": user.get('factory_location')}


@app.post("/logIN/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    sql = f"""SELECT username, user_role, user_info, user_firstname, user_lastname, user_contact, current_status, password, factory_location FROM software_users WHERE username='{form_data.username}' AND user_status = 'ACTIVE'"""
    conn = None
    # print(sql)
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        user = {"username": row[0], "user_role": row[1], "user_info": str(row[2]), "user_firstname": row[3], "user_lastname": row[4], "user_contact": row[5], "current_status": row[6], "password": row[7], "factory_location": str(row[8]) if len(row) > 8 and row[8] is not None and str(row[8]).strip() != '' else "Head Office"}
        print('user: ',  user.get('username'), user.get('password'))
        cur.close()
    except:
        PrintException()
        raise HTTPException(status_code=404, detail="Error Occurred while logging in!!!")
    finally:
        if conn is not None:
            conn.close()

    if not user or not verify_password(form_data.password, user.get('password')):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
    access_token = create_access_token(data={"sub": form_data.username})
    return {"access_token": access_token, "token_type": "bearer", "username": form_data.username, "user_role": user.get('user_role'), "user_info": str(user.get('user_info')), "user_firstname": user.get('user_firstname'), "user_lastname": user.get('user_lastname'), "user_contact": user.get('user_contact'), "current_status": user.get('current_status'), "factory_location": user.get('factory_location')}
    
def insert_fg_code(data: FGCodeRequest):
    # current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sql_query = """
        INSERT INTO public.fg_codes_details
        (pi_number, order_id, ean_number, purchorder, fg_code, start_qty, end_qty, production_qty, po_tot_qty, machine, operator)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()

        cur.execute(sql_query, (
            data.pi_number,
            data.order_id,
            data.ean_number,
            data.purchorder,
            data.fg_code,
            data.start_qty,
            data.end_qty,
            data.production_qty,
            data.po_tot_qty,
            data.machine,
            data.operator
        ))

        conn.commit()
        cur.close()
        # print("✅ FG Code Inserted Successfully")
    except Exception as e:
        print("❌ Database Error:", e)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn:
            conn.close()    

# api fetching pi 
@app.get("/api/Printing_API/getPINumber")
async def fetch_pi_func(machine: str, date: str | None = None, factory_location: str | None = None):
    start = time.time()
    if date is not None:
        plan_date = date
    else:
        today = datetime.today()
        formatted_date = today.strftime("%Y-%m-%d")
        plan_date = formatted_date
    try:
        res = await asyncio.to_thread(getPINumbers, machine, plan_date, factory_location)
        for item in res:
            item['shift'] = determine_shift(item['dateTime'])
            item['date'] = datetime.strptime(item['dateTime'], "%Y-%m-%d %H:%M").strftime("%d-%m-%Y")
            item['expected_delivery_date'] = (datetime.strptime(item['expected_delivery_date'], "%Y-%m-%d").strftime("%d-%m-%Y")  if item['expected_delivery_date'] else None)
            del item['dateTime']
        results = []
        pi_list = []
        for i in res:
            # print(i)
            if str(dict(i).get('status')) == 'To-Print':
                results.append(i)
                pi_list.append(str(dict(i).get('pi_number')))
            else:
                if str(dict(i).get('pi_number')) in pi_list:
                    pass
                else:
                    results.append(i)
            # print(pi_list)
        df = pd.DataFrame(results)
        df_unique = df.drop_duplicates()
        result_data = df_unique.to_dict(orient='records')
        return result_data
    except:
        PrintException()
        raise HTTPException(status_code=404, detail="Data not found")
    finally:
        end = time.time()
        print('Required Time: ', end-start)
    

class piDetails(BaseModel):
    pi_number: str 
    machine: str
    factory_location: Optional[str] = None

# api fetching pi details
@app.post("/api/Printing_API/getPIDetails")
async def fetch_pi_func(data: piDetails):
    start = time.time()
    pi_number = data.pi_number
    machine = data.machine
    try:
        # print(pi_number)
        brand_pi = pi_number.split('20')
        brand = brand_pi[0]
        ean_list = await asyncio.to_thread(get_distinct_ean, pi_number, machine, data.factory_location)
        # print(ean_list)
        # print(machine)
        if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
            if len(ean_list) == 1 and len(ean_list[0]) < 7:
                fetched_data = await asyncio.to_thread(get_pi_details_1, brand, pi_number, machine)
            else:
                fetched_data = await asyncio.to_thread(get_pi_details_2, brand, pi_number, machine)
        else:
            fetched_data = await asyncio.to_thread(get_pi_details_3, brand, pi_number, machine)
            print(fetched_data) 
    
        if len(fetched_data)>0 or fetched_data is not None:
            if brand == 'TT':
                res_data = [{'purchorder': str(int(d[0])), 'article_number': str(int(d[1])), 'status': d[2], 'quantity': d[3], 'size': d[4], 'stylecolor': d[5], 'bad_qty': d[6]} for d in fetched_data]
            elif brand == 'GC':
                res_data = [{'po_number': d[0], 'article_number': str(int(d[1])), 'status': d[2], 'quantity': d[3], 'descr': d[4], 'size': d[5], 'standard_size': d[6], 'bad_qty': d[7]} for d in fetched_data]
            elif brand in ['FP','ZL']:
                res_data = [{'article_number': str(int(d[0])), 'status': d[1], 'quantity': d[2], 'size': d[3], 'bad_qty': d[4]} for d in fetched_data]
            elif brand == 'SH':
                res_data = [{'article_number': str(int(d[0])), 'status': d[1], 'quantity': d[2], 'category1': d[3],'category2': d[4], 'bad_qty': d[5]} for d in fetched_data]
            elif brand == 'MN':
                res_data = [{'article_number': d[0], 'status': d[1], 'quantity': d[2], 'category1': d[3],'bad_qty': d[4]} for d in fetched_data]
            elif brand in ['SU', 'CC', 'BH', 'BL', 'WEL', 'TRI', 'ZE', 'ME', 'IH','CG','SN','RR','RL','BR','TG']:
                res_data = [{'article_number': str(int(d[0])), 'status': d[1], 'quantity': d[2], 'category1': d[3], 'category2': d[4], 'bad_qty': d[5]} for d in fetched_data]
            elif brand in ['NV', 'HP']:
                res_data = [{'article_number': str(int(d[0])), 'status': d[1], 'quantity': d[2], 'category1': d[3], 'bad_qty': d[4]} for d in fetched_data]
            elif brand in ['CP_AV', 'CP_BRAHMA', 'CP_OZ', 'BHG', 'ALOK','CL','HT','TS','MF','AR']:
                res_data = [{'article_number': str(int(d[0])), 'status': d[1], 'quantity': d[2], 'bad_qty': d[3]} for d in fetched_data]
    
        if len(res_data)>0:
            return res_data
        else:
            raise HTTPException(status_code=404, detail=f"Data not found ,PI- {pi_number}")
    except Exception as error:
        LOG_DETAILS = f'Error searching data for given {pi_number} for {machine} - {error}'
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        PrintException()
        raise HTTPException(status_code=404, detail=f"{pi_number} has been printed, please update.")
    finally:
        end = time.time()
        print('Required Time: ', end-start)


class Fetch_Data(BaseModel):
    pi_number: str
    ean_number: list[str]
    purch_order: list[str] 
    machine: str
    force_update: str
    fg_code: Optional[list[str]] = None

async def update_zero_diff(ean_number, purch_order, brand, pi_number, machine, updated_on, res_check, fg_code=None):
    try:
        start = time.time()
        ean_no = str(ean_number).replace('[','').replace(']','')
        purchorder = str(purch_order).replace('[','').replace(']','')
        tbl_orders = orders_Dict.get(brand)
        tbl_orders_details = orders_Details_Dict.get(brand)
        
        if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
            order_res = await asyncio.to_thread(update_orders_tbl, brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder,fg_code)
            details_res = await asyncio.to_thread(update_details_tbl, brand, tbl_orders_details, updated_on, pi_number, ean_no, machine, purchorder)
            
            res_data1 = await asyncio.to_thread(get_distinct_status, tbl_orders, pi_number, machine)
            orders_data1 = [i[0] for i in res_data1] 
            
            res_data2 = await asyncio.to_thread(get_distinct_eanno, pi_number, machine)
            plan_data2 = [i[0] for i in res_data2] # distinct ean number from production plan
            
            # print('orders_data1: ', orders_data1, '| plan_data2: ', plan_data2)
            if len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])<5:
                sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                # print(sql_query)
            elif len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])>5:
                sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                # print(sql_query)
            elif len(orders_data1)>=1 and len(plan_data2)==1 and 'To-be-Printed' in orders_data1:
                sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                # print(sql_query)
            elif len(orders_data1)>=1 and len(plan_data2)>1:
                sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                # print(sql_query)
            if sql_query is not None:
                conn = None
                try:
                    params = config()
                    conn = psycopg2.connect(**params)
                    cur = conn.cursor()
                    cur.execute(sql_query)
                    updated_rows = cur.rowcount
                    conn.commit()
                    cur.close()
                    # return updated_rows
                    # print(updated_rows)
                except (Exception, psycopg2.DatabaseError) as error:
                    LOG_DETAILS = f'Error searching data for given {pi_number} for {machine} - {error}'
                    await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
                    PrintException()
                    print(error)
                finally:
                    if conn is not None:
                        conn.close()
            else:
                PrintException()
                raise HTTPException(status_code=404, detail="Failed To Update")

        else:
            try:
                order_res = await asyncio.to_thread(Update_Prouduction_For_plclssim, brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder,fg_code)
                sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                # print(sql_query)
                conn = None
                try:
                    params = config()
                    conn = psycopg2.connect(**params)
                    cur = conn.cursor()
                    cur.execute(sql_query)
                    updated_rows = cur.rowcount
                    conn.commit()
                    cur.close()
                    # return updated_rows
                    # print(updated_rows)
                except (Exception, psycopg2.DatabaseError) as error:
                    LOG_DETAILS = f'Error updating data in production_plan for given {pi_number} for {machine} - {error}'
                    await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
                    PrintException()
                    print(error)
                finally:
                    if conn is not None:
                        conn.close()
            except Exception as error:
                LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
                await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
                PrintException()
                raise HTTPException(status_code=404, detail="Failed To Update")
            
        
        if brand in ['TT', 'SU', 'WEL', 'TRI']:
            query1 = f"SELECT SUM(CAST(quantity AS INTEGER)) as total_print_quantity, COUNT(ean_number) as article_count FROM {tbl_orders} WHERE pi_number='{pi_number}'"
            query2 = f"SELECT SUM(CAST(quantity AS INTEGER)) as total_printed_quantity, COUNT(ean_number) as printed_article_count FROM {tbl_orders} WHERE pi_number='{pi_number}' AND status='Printed'"
            query3 = f"SELECT SUM(CAST(quantity AS INTEGER)) as printed_quantity_tm, COUNT(ean_number) as printed_articles_tm FROM {tbl_orders} WHERE pi_number='{pi_number}' AND status='Printed' AND machine = '{machine}'"
        elif brand in ['CC', 'BH', 'HP', 'NV', 'HP', 'BHG', 'BL', 'ZE', 'CP_AV', 'CP_BRAHMA', 'CP_OZ', 'ALOK', 'ME', 'IH', 'GC','CG','FP','SN','SH','MN','CL','RR','RL','HT','ZL','BR','TG','TS','MF','AR']:
            query1 = f"SELECT SUM(CAST(po_tot_qty AS INTEGER)) as total_print_quantity, COUNT(ean_number) as article_count FROM {tbl_orders} WHERE pi_number='{pi_number}'"
            query2 = f"SELECT SUM(CAST(po_tot_qty AS INTEGER)) as total_printed_quantity, COUNT(ean_number) as printed_article_count FROM {tbl_orders} WHERE pi_number='{pi_number}' AND status='Printed'"
            query3 = f"SELECT SUM(CAST(po_tot_qty AS INTEGER)) as printed_quantity_tm, COUNT(ean_number) as printed_articles_tm FROM {tbl_orders} WHERE pi_number='{pi_number}' AND status='Printed' AND machine = '{machine}'"
        
        conn = None
        try:
            params = config()
            conn = psycopg2.connect(**params)
            cur = conn.cursor()
            cur.execute(query1)
            res_data1 = cur.fetchone()
            cur.execute(query2)
            res_data2 = cur.fetchone()
            cur.execute(query3)
            res_data3 = cur.fetchone()
            cur.close()
        except (Exception, psycopg2.DatabaseError) as error:
            LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
            await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
            PrintException()
            print(error)
        finally:
            if conn is not None:
                conn.close()
        
        # print({'res_check': res_check, 'data': {'Total_Print_Quantity': res_data1, 'Article_Count': res_data1, 'Total_Printed_Quantity': res_data2,
        #         'Printed_Articles_Count': res_data2, 'Printed_Quantity_(TM)': res_data3, 'Printed_Articles_(TM)': res_data3}})
        data = {'res_check': res_check, 'data': {'Total_Print_Quantity': res_data1[0], 'Article_Count': res_data1[1], 'Total_Printed_Quantity': res_data2[0],
                'Printed_Articles_Count': res_data2[1], 'Printed_Quantity_(TM)': res_data3[0], 'Printed_Articles_(TM)': res_data3[1]}}
        # print('machine: ', machine)
        
        # update end printing date at order date tracker and at portal
        if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
            if len(orders_data1) == 1 and orders_data1[0] == 'Printed':
                await asyncio.to_thread(update_portal_printing, pi_number)
                await asyncio.to_thread(update_local_completed, pi_number)

        # if machine in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3']:
        #     # move_workorder_folder
        #     folder_url = f"http://192.168.1.100:5015/api/printing_api/move_workorder_folder_printing?pi_number={pi_number}"
        #     folder_response = requests.post(folder_url)
        #     print(folder_response)
        return data

    except (Exception, psycopg2.DatabaseError) as error:
        LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        PrintException()
        raise HTTPException(status_code=404, detail=f"Error occurred while updating data for {pi_number} and {machine}")
    finally:
        end = time.time()
        print(end-start)


@app.post("/api/Printing_API/update_fetch_data")
async def get_data(fetch_data: Fetch_Data):
    pi_number = fetch_data.pi_number
    ean_number = fetch_data.ean_number
    purch_order = fetch_data.purch_order
    machine = fetch_data.machine
    force_update = fetch_data.force_update
    updated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fg_code=fetch_data.fg_code
    
    brand_pi = pi_number.split('20')
    brand = brand_pi[0]
    
    res_check = await asyncio.to_thread(getQtyCheck, brand, machine, pi_number, ean_number, purch_order)    
    print('res_check: ', res_check)
    if force_update == 'NO':
        if res_check.get('diff') > 0:
            return {'res_check': res_check, 'data': {'Total_Print_Quantity': 0, 'Article_Count': 0, 'Total_Printed_Quantity': 0,
                    'Printed_Articles_Count': 0, 'Printed_Quantity_(TM)': 0, 'Printed_Articles_(TM)': 0}}
            # raise HTTPException(status_code=404, detail=f"Failed To Update As Order Quantity is {res_check.get('order_qty')} And Production Quantity is {res_check.get('prod_qty')}")
        else:
            res = await update_zero_diff(ean_number, purch_order, brand, pi_number, machine, updated_on, res_check,fg_code)
            return res

    else:
        try:
            ean_no = str(ean_number).replace('[','').replace(']','')
            purchorder = str(purch_order).replace('[','').replace(']','')
            
            tbl_orders = orders_Dict.get(brand)
            tbl_orders_details = orders_Details_Dict.get(brand)

            if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:                
                order_res = await asyncio.to_thread(update_orders_tbl, brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder,fg_code)
                details_res = await asyncio.to_thread(update_details_tbl, brand, tbl_orders_details, updated_on, pi_number, ean_no, machine, purchorder)
                # print(order_res)
                # print(details_res)
                            
                res_data1 = await asyncio.to_thread(get_distinct_status, tbl_orders, pi_number, machine)
                orders_data1 = [i[0] for i in res_data1] # distinct status from orders table
                
                res_data2 = await asyncio.to_thread(get_distinct_eanno, pi_number, machine)
                plan_data2 = [i[0] for i in res_data2] # distinct ean number from production plan
                
                # print('orders_data1: ', orders_data1, '| plan_data2: ', plan_data2)
                if len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])<5:
                    sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
                elif len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])>5:
                    sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
                elif len(orders_data1)>=1 and len(plan_data2)==1 and 'To-be-Printed' in orders_data1:
                    sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
                elif len(orders_data1)>=1 and len(plan_data2)>1:
                    sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
                if sql_query is not None:
                    conn = None
                    try:
                        params = config()
                        conn = psycopg2.connect(**params)
                        cur = conn.cursor()
                        cur.execute(sql_query)
                        updated_rows = cur.rowcount
                        conn.commit()
                        cur.close()
                        # return updated_rows
                        # print(updated_rows)
                    except (Exception, psycopg2.DatabaseError) as error:
                        PrintException()
                        print(error)
                    finally:
                        if conn is not None:
                            conn.close()
                else:
                    raise HTTPException(status_code=404, detail="Failed To Update")

            else:
                try:
                    order_res = await asyncio.to_thread(Update_Prouduction_For_plclssim, brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder,fg_code)
                    sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
                    conn = None
                    try:
                        params = config()
                        conn = psycopg2.connect(**params)
                        cur = conn.cursor()
                        cur.execute(sql_query)
                        updated_rows = cur.rowcount
                        conn.commit()
                        cur.close()
                        # return updated_rows
                        # print(updated_rows)
                    except (Exception, psycopg2.DatabaseError) as error:
                        LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
                        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
                        PrintException()
                        print(error)
                    finally:
                        if conn is not None:
                            conn.close()
                except:
                    PrintException()
                    raise HTTPException(status_code=404, detail="Failed To Update")
                    
            
            if brand in ['TT', 'SU', 'WEL', 'TRI']:
                query1 = f"SELECT SUM(CAST(quantity AS INTEGER)) as total_print_quantity, COUNT(ean_number) as article_count FROM {tbl_orders} WHERE pi_number='{pi_number}'"
                query2 = f"SELECT SUM(CAST(quantity AS INTEGER)) as total_printed_quantity, COUNT(ean_number) as printed_article_count FROM {tbl_orders} WHERE pi_number='{pi_number}' AND status='Printed'"
                query3 = f"SELECT SUM(CAST(quantity AS INTEGER)) as printed_quantity_tm, COUNT(ean_number) as printed_articles_tm FROM {tbl_orders} WHERE pi_number='{pi_number}' AND status='Printed' AND machine = '{machine}'"
            elif brand in ['CC', 'BH', 'HP', 'NV', 'HP', 'BHG', 'BL', 'ZE', 'CP_AV', 'CP_BRAHMA', 'CP_OZ', 'ALOK', 'ME', 'IH', 'GC','CG','FP','SN','SH','MN','CL','RR','RL','HT','ZL','BR','TG','TS','MF','AR']:
                query1 = f"SELECT SUM(CAST(po_tot_qty AS INTEGER)) as total_print_quantity, COUNT(ean_number) as article_count FROM {tbl_orders} WHERE pi_number='{pi_number}'"
                query2 = f"SELECT SUM(CAST(po_tot_qty AS INTEGER)) as total_printed_quantity, COUNT(ean_number) as printed_article_count FROM {tbl_orders} WHERE pi_number='{pi_number}' AND status='Printed'"
                query3 = f"SELECT SUM(CAST(po_tot_qty AS INTEGER)) as printed_quantity_tm, COUNT(ean_number) as printed_articles_tm FROM {tbl_orders} WHERE pi_number='{pi_number}' AND status='Printed' AND machine = '{machine}'"
        
            conn = None
            try:
                params = config()
                conn = psycopg2.connect(**params)
                cur = conn.cursor()
                cur.execute(query1)
                res_data1 = cur.fetchone()
                cur.execute(query2)
                res_data2 = cur.fetchone()
                cur.execute(query3)
                res_data3 = cur.fetchone()
                cur.close()
            except (Exception, psycopg2.DatabaseError) as error:
                LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
                await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
                PrintException()
                print(error)
            finally:
                if conn is not None:
                    conn.close()
            
            data = {'res_check': res_check, 'data': {'Total_Print_Quantity': res_data1[0], 'Article_Count': res_data1[1], 'Total_Printed_Quantity': res_data2[0],
                    'Printed_Articles_Count': res_data2[1], 'Printed_Quantity_(TM)': res_data3[0], 'Printed_Articles_(TM)': res_data3[1]}}
            # print(data)
            # print('machine: ', machine)
            
            # update end printing date at order date tracker and at portal
            if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
                if len(orders_data1) == 1 and orders_data1[0] == 'Printed':
                    await asyncio.to_thread(update_portal_printing, pi_number)
                    await asyncio.to_thread(update_local_completed, pi_number)

            # if machine in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3']:
            #     # move_workorder_folder
            #     folder_url = f"http://192.168.1.100:5015/api/printing_api/move_workorder_folder_printing?pi_number={pi_number}"
            #     folder_response = requests.post(folder_url)
            #     print(folder_response)
            return data
        
        except (Exception, psycopg2.DatabaseError) as error:
            LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
            await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
            PrintException()
            raise HTTPException(status_code=404, detail=f"Error occurred while updating data for {pi_number} and {machine}")


# epc generation api
class epcGenerationData(BaseModel):
    pi_number: str 
    ean_number: str 
    purch_order: str 
    quantity: int | str
    file_output_type: str 
    machine: str 
    version_no: str 
    operator: str
    # ean_all: bool = False

class epcGenerationList(BaseModel):
    insertData: List[epcGenerationData]  
    offline_confirmed: Optional[bool] = False

async def convert_to_dict_logs(epcGenerationData):
    return {
        'pi_number': epcGenerationData.pi_number,
        'ean_number': epcGenerationData.ean_number, 
        'purch_order': epcGenerationData.purch_order, 
        'quantity': epcGenerationData.quantity,
        'machine': epcGenerationData.machine
    }

@app.post("/api/Printing_API/epc_generation")
async def epc_generation_func(data: epcGenerationList):
    # try:
    start = time.time()
    today = datetime.now() 
    update_date = today.strftime('%Y-%m-%d %H:%M:%S')  
    # print('Details: ', (data.insertData))
    
    pi_number = data.insertData[0].pi_number
    machine = data.insertData[0].machine
    operator = data.insertData[0].operator
    # ean_number=data.insertData[0].ean_number
    brand_pi = pi_number.split('20')
    brand = brand_pi[0]
    # print(brand)
    # print('ean_number',ean_number)
    
    # check order is Deleted
    order_count_check = check_isdeleted(pi_number) 
    is_offline = False
    if order_count_check is None:
         is_offline = True
         order_count_check=check_isdeleted_inorderdate(pi_number)
    if order_count_check == 1:
        raise HTTPException(status_code=404, detail=f"""{pi_number} is Deleted. Cannot Allocate""")

    # check if order is not confirmed
    order_count_check = check_order_confirmed(brand, pi_number)
    if order_count_check == 0:
        raise HTTPException(status_code=404, detail="PI and Artwork are not confirmed!!!")

    # check allocated PI Count
    allocated_count_check = await asyncio.to_thread(allocated_count, machine)
    if allocated_count_check >= 200:
        raise HTTPException(status_code=404, detail=f"Allocated PI count {allocated_count_check} reached the limit (max 200). Please update existing PIs.")
        
    # check if order on Hold
    order_count_check = check_isHold(pi_number)
    if order_count_check is None:
         is_offline = True
         order_count_check=check_isHold_order_date_tracker(pi_number)
         
    if is_offline and not data.offline_confirmed:
        LOG_DETAILS = f"unable to check in Portal we are check with our local DB for (IsDeleted OR IsHold) for {pi_number}"
        order_id=get_order_id(pi_number)
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS,order_id)
        raise HTTPException(status_code=400, detail="OFFLINE_WARNING: You are now offline.")
        
    if order_count_check == 1:
        raise HTTPException(status_code=404, detail=f"""{pi_number} is on Hold. Cannot Allocate""")

    ean_number_list = [int(d.ean_number) for d in data.insertData]
    # print('ean_number_list',ean_number_list)
    local_order_qty = get_local_order_qty(brand, pi_number,machine,ean_number_list)
    local_details_qty = get_local_details_qty(brand, pi_number,machine,ean_number_list)
    # print('local_qty vs Details Qty',local_order_qty, local_details_qty)
    if local_order_qty != local_details_qty:
        raise HTTPException(status_code=404, detail=f"Quantity mismatch: PI quantity = {local_order_qty}, EPC count = {local_details_qty}.")
        


    qty_data = [int(d.quantity) for d in data.insertData]
    qty = sum(qty_data)
    # print('Quantity: ', qty)

    LOG_DATA = [await convert_to_dict_logs(entry) for entry in data.insertData]
    LOG_DATA_JSON = json.dumps(LOG_DATA)
    LOG_DETAILS = f'Allocated For pi_number {pi_number} and Machine {machine} having input "{LOG_DATA_JSON}"'
    # print(LOG_DETAILS)
    # await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
    
    distinct_ean_data = await asyncio.to_thread(get_distinct_eanno, pi_number, machine)
    if brand in ['CP_AV', 'CP_BRAHMA', 'CP_OZ']:
        if machine in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
        #  await asyncio.to_thread(update_order_status_plclssim, brand, pi_number, machine)
         conn = None
         params = config()
         conn = psycopg2.connect(**params)
         for d in data.insertData:
            await asyncio.to_thread(update_order_status, conn, brand, d.pi_number, d.ean_number, d.machine, d.purch_order,distinct_ean_data)
         if conn is not None:
            conn.close()
            await asyncio.to_thread(update_machine_plclssim, brand, pi_number, machine, operator)
        else:
            params = config()
            conn = psycopg2.connect(**params)
            # print('insertData se pahle',data.insertData)
            for d in data.insertData:
                await asyncio.to_thread(update_order_status, conn, brand, d.pi_number, d.ean_number, d.machine, d.purch_order, distinct_ean_data)
                await asyncio.to_thread(update_machine, conn, brand, d.pi_number, d.ean_number, machine, d.operator, d.purch_order)
            if conn is not None:
                conn.close()
        return 'Allocated Generated Successfully!!!'
    
    # epc_data = [{'customer': brand, 'pi_number': d.pi_number, 'ean_number': d.ean_number, 'purch_order': d.purch_order, 'quantity': d.quantity, 'machine': d.machine, 'operator': d.operator} for d in data.insertData]
    if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
        await asyncio.to_thread(allocate_portal_printing, pi_number, machine)
        await asyncio.to_thread(update_local_start, pi_number) # update start printing date at order date tracker
    
    # check if epc exists or not
    detailsCount = await asyncio.to_thread(get_details_count, brand, pi_number)
    if detailsCount > 0:
        print('*'*15,'detailsCount_1: ', detailsCount,'*'*15)
        pass
    else:
        exception_alert(f"EPCs not found for PI number {pi_number}, allocated on machine '{machine}' by operator '{operator}'.")
        raise HTTPException(status_code=404, detail=f"EPC's not found for pi_number {pi_number},Pls wait...")

        # ordersCount = await asyncio.to_thread(get_orders_count, brand, pi_number)
        # updated_rows = await asyncio.to_thread(update_order_tbl_epc, brand, pi_number)
        # details_count = 0
        # while ordersCount != details_count:        
        #     # print('details_count: ', details_count)
        #     details_count = await asyncio.to_thread(get_details_count, brand, pi_number)
        #     time.sleep(5)
        # if ordersCount == details_count:
        #     detailsCount = details_count
        #     print('*'*15,'detailsCount_2: ', detailsCount,'*'*15)
        #     await asyncio.to_thread(update_not_allocated, brand, pi_number)
    
    if machine in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
        # await asyncio.to_thread(update_order_status_plclssim, brand, pi_number, machine)
        conn = None
        params = config()
        conn = psycopg2.connect(**params)
        for d in data.insertData:
            await asyncio.to_thread(update_order_status, conn, brand, d.pi_number, d.ean_number, d.machine, d.purch_order, distinct_ean_data)
        if conn is not None:
            conn.close()
        await asyncio.to_thread(update_machine_plclssim, brand, pi_number, machine, operator)
    else:
        conn = None
        params = config()
        conn = psycopg2.connect(**params)
        for d in data.insertData:
            await asyncio.to_thread(update_order_status, conn, brand, d.pi_number, d.ean_number, d.machine, d.purch_order, distinct_ean_data)
            await asyncio.to_thread(update_machine, conn, brand, d.pi_number, d.ean_number, machine, d.operator, d.purch_order)
        if conn is not None:
            conn.close()
        
    if isinstance(detailsCount, str):
        raise HTTPException(status_code=404, detail=f"EPC Generation For {pi_number} Failed due to pi_confirmed or artwork_confirmed is Null!!!")
    elif detailsCount > 0:
        end = time.time()
        print(end-start)
        order_id=get_order_id(pi_number)
        # LOG_DETAILS = f'Generated EPCs For pi_number {pi_number} and Machine {machine} of quantity {qty} in {end-start}s'
        # await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS,order_id)
        return 'EPC Generated Successfully!!!'
    else:
        for d in data.insertData:
            await asyncio.to_thread(update_order_status_failed, d.pi_number, d.ean_number, d.machine, d.purch_order, distinct_ean_data)                
        raise HTTPException(status_code=404, detail=f"Error occurred while sending epc generation request for {data.insertData[0].pi_number} and {data.insertData[0].machine}")


# allocation for sb-walmart
class epcGenerationData_SBWalmart(BaseModel):
    pi_number: str 
    ean_number: str 
    purch_order: str 
    quantity: int | str
    file_output_type: str 
    machine: str 
    version_no: str 
    operator: str
    batch_no: str
    # ean_all: bool = False

class epcGenerationList_SBWalmart(BaseModel):
    insertData: List[epcGenerationData_SBWalmart]  
    offline_confirmed: Optional[bool] = False

def convert_to_dict_logs_sb(epcGenerationData):
    return {
        'pi_number': epcGenerationData.pi_number,
        'ean_number': epcGenerationData.ean_number, 
        'purch_order': epcGenerationData.purch_order, 
        'quantity': epcGenerationData.quantity,
        'machine': epcGenerationData.machine,
        'batch_no': epcGenerationData.batch_no
    }

@app.post("/api/Printing_API/Walmart_sb/epc_generation")
async def epc_generation_func(data: epcGenerationList_SBWalmart):
    # try:
    start = time.time()
    today = datetime.now() 
    update_date = today.strftime('%Y-%m-%d %H:%M:%S')  
    # print('Details: ', len(data.insertData))
    
    pi_number = data.insertData[0].pi_number
    machine = data.insertData[0].machine
    operator = data.insertData[0].operator
    brand_pi = pi_number.split('20')
    brand = brand_pi[0]
    # print(brand)

        # check order is Deleted
    order_count_check = check_isdeleted(pi_number) 
    is_offline = False
    if order_count_check is None:
         is_offline = True
         order_count_check=check_isdeleted_inorderdate(pi_number)
    if order_count_check == 1:
        raise HTTPException(status_code=404, detail=f"""{pi_number} is Deleted. Cannot Allocate""")

    # check if order is confirmed
    order_count_check = check_order_confirmed(brand, pi_number)
    if order_count_check == 0:
        raise HTTPException(status_code=404, detail="PI and Artwork are not confirmed!!!")
        
    # check if order on Hold
    order_count_check = check_isHold(pi_number)
    if order_count_check is None:
         is_offline = True
         order_count_check=check_isHold_order_date_tracker(pi_number)
         
    if is_offline and not data.offline_confirmed:
        LOG_DETAILS = f"unable to check in Portal we are check with our local DB for (IsDeleted OR IsHold) for {pi_number}"
        order_id=get_order_id(pi_number)
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS,order_id)
        raise HTTPException(status_code=400, detail="OFFLINE_WARNING: You are now offline.")
        
    if order_count_check == 1:
        raise HTTPException(status_code=404, detail=f"""{pi_number} is on Hold. Cannot Allocate""")
    
    ean_number_list = [int(d.ean_number) for d in data.insertData]
    # print('ean_number_list',ean_number_list)
    local_order_qty = get_local_order_qty(brand, pi_number,machine,ean_number_list)
    local_details_qty = get_local_details_qty(brand, pi_number,machine,ean_number_list)
    # print('local_qty vs Details Qty',local_order_qty, local_details_qty)
    if local_order_qty != local_details_qty:
        raise HTTPException(status_code=404, detail=f"Quantity mismatch: PI quantity = {local_order_qty}, EPC count = {local_details_qty}.")
    
    qty_data = [int(d.quantity) for d in data.insertData]
    qty = sum(qty_data)
    # print('Quantity: ', qty)

    LOG_DATA = [convert_to_dict_logs_sb(entry) for entry in data.insertData]
    LOG_DATA_JSON = json.dumps(LOG_DATA)
    LOG_DETAILS = f'allocated For pi_number {pi_number} and Machine {machine} having input "{LOG_DATA_JSON}"'
    # print(LOG_DETAILS)
    # await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
    
    # epc_data = [{'customer': brand, 'pi_number': d.pi_number, 'ean_number': d.ean_number, 'purch_order': d.purch_order, 'quantity': d.quantity, 'machine': d.machine, 'operator': d.operator} for d in data.insertData]
    await asyncio.to_thread(allocate_portal_printing, pi_number, machine) # update start printing date at portal
    await asyncio.to_thread(update_local_start, pi_number) # update start printing date at order date tracker

    # check if epc exists or not
    detailsCount = await asyncio.to_thread(get_details_count, brand, pi_number)
    if detailsCount > 0:
        print('*'*15,'detailsCount_1: ', detailsCount,'*'*15)
        pass
    else:
        exception_alert(f"EPCs not found for PI number {pi_number}, allocated on machine '{machine}' by operator '{operator}'.")
        raise HTTPException(status_code=404, detail=f"EPC's not found for pi_number {pi_number}")

        # ordersCount = await asyncio.to_thread(get_orders_count, brand, pi_number)
        # # updated_rows = await asyncio.to_thread(update_order_tbl_epc, brand, pi_number)
        # details_count = 0
        # while ordersCount != details_count:        
        #     # print('details_count: ', details_count)
        #     details_count = await asyncio.to_thread(get_details_count, brand, pi_number)
        #     time.sleep(5)
        # if ordersCount == details_count:
        #     detailsCount = details_count
        #     print('*'*15,'detailsCount_2: ', detailsCount,'*'*15)
        #     await asyncio.to_thread(update_not_allocated, brand, pi_number)
    
    # update status
    distinct_ean_data = await asyncio.to_thread(get_distinct_eanno, pi_number, machine) # get distinct ean from production plan
    for d in data.insertData:
        await asyncio.to_thread(update_order_status_sb_walmart, brand, d.pi_number, d.ean_number, d.machine, d.purch_order, distinct_ean_data)
        await asyncio.to_thread(update_machine_sb_walmart, brand, d.pi_number, d.ean_number, machine, d.operator, d.purch_order, d.batch_no)
        
    if isinstance(detailsCount, str):
        raise HTTPException(status_code=404, detail=f"EPC Generation For {pi_number} Failed due to pi_confirmed or artwork_confirmed is Null!!!")
    elif detailsCount > 0:
        end = time.time()
        print(end-start)
        order_id=get_order_id(pi_number)
        # LOG_DETAILS = f'Generated EPCs For pi_number {pi_number} and Machine {machine} of quantity {qty} in {end-start}s'
        # await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS,order_id)

        return 'Allocated Generated Successfully!!!'
    else:
        for d in data.insertData:
            await asyncio.to_thread(update_order_status_failed, d.pi_number, d.ean_number, d.machine, d.purch_order, distinct_ean_data)                
        raise HTTPException(status_code=404, detail=f"Error occurred while sending epc generation request for {data.insertData[0].pi_number} and {data.insertData[0].machine}")


# update for sb-walmart
class Update_Data_SBWalmart(BaseModel):
    pi_number: str
    ean_number: list[str]
    purch_order: list[str] 
    machine: str
    force_update: str
    fg_code: Optional[list[str]] = None

async def update_zero_diff_sb(ean_number, purch_order, brand, pi_number, machine, updated_on, res_check, fg_code=None):
    try:
        # print('update_zero_diff', ean_number, purch_order, brand, pi_number, machine, updated_on, res_check)
        ean_no = str(ean_number).replace('[','').replace(']','')
        purchorder = str(purch_order).replace('[','').replace(']','')
        tbl_orders = orders_Dict.get(brand)
        tbl_orders_details = orders_Details_Dict.get(brand)
        
        details_res = await asyncio.to_thread(update_details_tbl_sb_walmart, brand, tbl_orders_details, updated_on, pi_number, ean_no, machine, purchorder)
        # print('Rows updated in details_res: ', details_res)            
        get_distinct_details_status = await asyncio.to_thread(get_distinct_status_with_ean, brand, tbl_orders_details, pi_number, ean_no, purchorder)    
            
        if len(get_distinct_details_status) == 1 and get_distinct_details_status[0][0] == 'Printed':
            order_res = await asyncio.to_thread(update_orders_tbl_sb_walmart, brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder,fg_code)
            # print('Rows updated in orders_res: ', order_res)    

            res_data1 = await asyncio.to_thread(get_distinct_status, tbl_orders, pi_number, machine)
            orders_data1 = [i[0] for i in res_data1] 
                    
            res_data2 = await asyncio.to_thread(get_distinct_eanno, pi_number, machine)
            plan_data2 = [i[0] for i in res_data2] # distinct ean number from production plan
    
            # print('orders_data1: ', orders_data1, '| plan_data2: ', plan_data2)
            if len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])<5:
                    sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
            elif len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])>5:
                    sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
            elif len(orders_data1)>=1 and len(plan_data2)==1 and 'To-be-Printed' in orders_data1:
                    sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
            elif len(orders_data1)>=1 and len(plan_data2)>1:
                    sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                    # print(sql_query)
            if sql_query is not None:
                    conn = None
                    try:
                        params = config()
                        conn = psycopg2.connect(**params)
                        cur = conn.cursor()
                        cur.execute(sql_query)
                        updated_rows = cur.rowcount
                        conn.commit()
                        cur.close()
                        # return updated_rows
                        # print(updated_rows)
                    except (Exception, psycopg2.DatabaseError) as error:
                        LOG_DETAILS = f'Error searching data for given {pi_number} for {machine} - {error}'
                        save_log(f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
                        PrintException()
                        print(error)
                    finally:
                        if conn is not None:
                            conn.close()
            else:
                    PrintException()
                    raise HTTPException(status_code=404, detail="Failed To Update")
        else:
                await asyncio.to_thread(revert_orders_status_sb_walmart, brand, tbl_orders, pi_number, ean_no, machine, purchorder)
                res_data1 = await asyncio.to_thread(get_distinct_status, tbl_orders, pi_number, machine)
                orders_data1 = [i[0] for i in res_data1] # distinct status from orders table
                                
                res_data2 = await asyncio.to_thread(get_distinct_eanno, pi_number, machine)
                plan_data2 = [i[0] for i in res_data2] # distinct ean number from production plan
                    
                # print('orders_data1: ', orders_data1, '| plan_data2: ', plan_data2)
                if len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])<5:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                elif len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])>5:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                elif len(orders_data1)>=1 and len(plan_data2)==1 and 'To-be-Printed' in orders_data1:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                elif len(orders_data1)>=1 and len(plan_data2)>1:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                if sql_query is not None:
                            conn = None
                            try:
                                params = config()
                                conn = psycopg2.connect(**params)
                                cur = conn.cursor()
                                cur.execute(sql_query)
                                updated_rows = cur.rowcount
                                conn.commit()
                                cur.close()
                                # return updated_rows
                                # print(updated_rows)
                            except (Exception, psycopg2.DatabaseError) as error:
                                PrintException()
                                # print(error)
                            finally:
                                if conn is not None:
                                    conn.close()            
        
        if brand in ['TT','WEL', 'TRI']:
            query1 = f"SELECT SUM(CAST(quantity AS INTEGER)) as total_print_quantity, COUNT(ean_number) as article_count FROM {tbl_orders} WHERE pi_number='{pi_number}'"
            query2 = f"SELECT COUNT(*) as total_printed_quantity, COUNT(ean_number) as printed_article_count FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND status='Printed'"
            query3 = f"SELECT COUNT(*) as printed_quantity_tm, COUNT(ean_number) as printed_articles_tm FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND status='Printed' AND machine = '{machine}'"
        elif brand in ['HP', 'NV']:
            query1 = f"SELECT SUM(CAST(po_tot_qty AS INTEGER)) as total_print_quantity, COUNT(ean_number) as article_count FROM {tbl_orders} WHERE pi_number='{pi_number}'"
            query2 = f"SELECT COUNT(*) as total_printed_quantity, COUNT(ean_number) as printed_article_count FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND status='Printed'"
            query3 = f"SELECT COUNT(*) as printed_quantity_tm, COUNT(ean_number) as printed_articles_tm FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND status='Printed' AND machine = '{machine}'"
        
        conn = None
        try:
            params = config()
            conn = psycopg2.connect(**params)
            cur = conn.cursor()
            cur.execute(query1)
            res_data1 = cur.fetchone()
            cur.execute(query2)
            res_data2 = cur.fetchone()
            cur.execute(query3)
            res_data3 = cur.fetchone()
            cur.close()
        except (Exception, psycopg2.DatabaseError) as error:
            LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
            await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
            PrintException()
            print(error)
        finally:
            if conn is not None:
                conn.close()
        
        # print({'res_check': res_check, 'data': {'Total_Print_Quantity': res_data1, 'Article_Count': res_data1, 'Total_Printed_Quantity': res_data2,
        #         'Printed_Articles_Count': res_data2, 'Printed_Quantity_(TM)': res_data3, 'Printed_Articles_(TM)': res_data3}})
        data = {'res_check': res_check, 'data': {'Total_Print_Quantity': res_data1[0], 'Article_Count': res_data1[1], 'Total_Printed_Quantity': res_data2[0],
                'Printed_Articles_Count': res_data2[1], 'Printed_Quantity_(TM)': res_data3[0], 'Printed_Articles_(TM)': res_data3[1]}}
        # print('machine: ', machine)
        
        # update end printing date at order date tracker and at portal
        if len(orders_data1) == 1 and orders_data1[0] == 'Printed':
            await asyncio.to_thread(update_portal_printing, pi_number)
            await asyncio.to_thread(update_local_completed, pi_number)

        return data

    except (Exception, psycopg2.DatabaseError) as error:
        LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        PrintException()
        raise HTTPException(status_code=404, detail=f"Error occurred while updating data for {pi_number} and {machine}")


@app.post("/api/Printing_API/Walmart_sb/update_fetch_data")
async def get_data(fetch_data: Update_Data_SBWalmart):
    pi_number = fetch_data.pi_number
    ean_number = fetch_data.ean_number
    purch_order = fetch_data.purch_order
    machine = fetch_data.machine
    force_update = fetch_data.force_update
    updated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fg_code=fetch_data.fg_code
    
    brand_pi = pi_number.split('20')
    brand = brand_pi[0]
    
    res_check = await asyncio.to_thread(getQtyCheck_SB_Walmart, brand, machine, pi_number, ean_number, purch_order)    
    # print('res_check: ', res_check)
    if force_update == 'NO':
        if res_check.get('diff') > 0:
            return {'res_check': res_check, 'data': {'Total_Print_Quantity': 0, 'Article_Count': 0, 'Total_Printed_Quantity': 0,
                    'Printed_Articles_Count': 0, 'Printed_Quantity_(TM)': 0, 'Printed_Articles_(TM)': 0}}
        else:
            res = await update_zero_diff_sb(ean_number, purch_order, brand, pi_number, machine, updated_on, res_check, fetch_data.fg_code)
            return res

    else:
        try:
            ean_no = str(ean_number).replace('[','').replace(']','')
            purchorder = str(purch_order).replace('[','').replace(']','')
            
            tbl_orders = orders_Dict.get(brand)
            tbl_orders_details = orders_Details_Dict.get(brand)

            details_res = await asyncio.to_thread(update_details_tbl_sb_walmart, brand, tbl_orders_details, updated_on, pi_number, ean_no, machine, purchorder)
            # print('Rows updated in details_res: ', details_res)
            get_distinct_details_status = await asyncio.to_thread(get_distinct_status_with_ean, brand, tbl_orders_details, pi_number, ean_no, purchorder)            
            # print('get_distinct_status_with_ean: ', get_distinct_details_status)

            if len(get_distinct_details_status) == 1 and get_distinct_details_status[0][0] == 'Printed':
                    order_res = await asyncio.to_thread(update_orders_tbl_sb_walmart, brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder,fg_code)
                    # print('Rows updated in orders_res: ', order_res)

                    res_data1 = await asyncio.to_thread(get_distinct_status, tbl_orders, pi_number, machine)
                    orders_data1 = [i[0] for i in res_data1] # distinct status from orders table
                                
                    res_data2 = await asyncio.to_thread(get_distinct_eanno, pi_number, machine)
                    plan_data2 = [i[0] for i in res_data2] # distinct ean number from production plan
                            
                    # print('orders_data1: ', orders_data1, '| plan_data2: ', plan_data2)
                    if len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])<5:
                            sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                    elif len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])>5:
                            sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                    elif len(orders_data1)>=1 and len(plan_data2)==1 and 'To-be-Printed' in orders_data1:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                    elif len(orders_data1)>=1 and len(plan_data2)>1:
                            sql_query = f"""UPDATE production_plan SET order_status='Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                    if sql_query is not None:
                            conn = None
                            try:
                                params = config()
                                conn = psycopg2.connect(**params)
                                cur = conn.cursor()
                                cur.execute(sql_query)
                                updated_rows = cur.rowcount
                                conn.commit()
                                cur.close()
                                # return updated_rows
                                # print(updated_rows)
                            except (Exception, psycopg2.DatabaseError) as error:
                                PrintException()
                                print(error)
                            finally:
                                if conn is not None:
                                    conn.close()
                    else:
                            raise HTTPException(status_code=404, detail="Failed To Update")
            else:
                    await asyncio.to_thread(revert_orders_status_sb_walmart, brand, tbl_orders, pi_number, ean_no, machine, purchorder)
                    res_data1 = await asyncio.to_thread(get_distinct_status, tbl_orders, pi_number, machine)
                    orders_data1 = [i[0] for i in res_data1] # distinct status from orders table
                                
                    res_data2 = await asyncio.to_thread(get_distinct_eanno, pi_number, machine)
                    plan_data2 = [i[0] for i in res_data2] # distinct ean number from production plan
                    
                    # print('orders_data1: ', orders_data1, '| plan_data2: ', plan_data2)
                    if len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])<5:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                    elif len(orders_data1)==1 and len(plan_data2)==1 and len(plan_data2[0])>5:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                    elif len(orders_data1)>=1 and len(plan_data2)==1 and 'To-be-Printed' in orders_data1:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                    elif len(orders_data1)>=1 and len(plan_data2)>1:
                            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number IN ({ean_no}) AND STATUS = 'ACTIVE'"""
                            # print(sql_query)
                    if sql_query is not None:
                            conn = None
                            try:
                                params = config()
                                conn = psycopg2.connect(**params)
                                cur = conn.cursor()
                                cur.execute(sql_query)
                                updated_rows = cur.rowcount
                                conn.commit()
                                cur.close()
                                # return updated_rows
                                # print(updated_rows)
                            except (Exception, psycopg2.DatabaseError) as error:
                                PrintException()
                                print(error)
                            finally:
                                if conn is not None:
                                    conn.close()
                                    
        except (Exception, psycopg2.DatabaseError) as error:
                LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
                await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
                PrintException()
                raise HTTPException(status_code=404, detail=f"Error occurred while updating data for {pi_number} and {machine}")

        if brand in ['TT','WEL', 'TRI']:
            query1 = f"SELECT SUM(CAST(quantity AS INTEGER)) as total_print_quantity, COUNT(ean_number) as article_count FROM {tbl_orders} WHERE pi_number='{pi_number}'"
            query2 = f"SELECT COUNT(*) as total_printed_quantity, COUNT(ean_number) as printed_article_count FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND status='Printed'"
            query3 = f"SELECT COUNT(*) as printed_quantity_tm, COUNT(ean_number) as printed_articles_tm FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND status='Printed' AND machine = '{machine}'"
        elif brand in ['HP', 'NV']:
            query1 = f"SELECT SUM(CAST(po_tot_qty AS INTEGER)) as total_print_quantity, COUNT(ean_number) as article_count FROM {tbl_orders} WHERE pi_number='{pi_number}'"
            query2 = f"SELECT COUNT(*) as total_printed_quantity, COUNT(ean_number) as printed_article_count FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND status='Printed'"
            query3 = f"SELECT COUNT(*) as printed_quantity_tm, COUNT(ean_number) as printed_articles_tm FROM {tbl_orders_details} WHERE pi_number='{pi_number}' AND status='Printed' AND machine = '{machine}'"
        
        conn = None
        try:
                params = config()
                conn = psycopg2.connect(**params)
                cur = conn.cursor()
                cur.execute(query1)
                res_data1 = cur.fetchone()
                cur.execute(query2)
                res_data2 = cur.fetchone()
                cur.execute(query3)
                res_data3 = cur.fetchone()
                cur.close()
        except (Exception, psycopg2.DatabaseError) as error:
                LOG_DETAILS = f'Error updating data for given {pi_number} for {machine} - {error}'
                await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
                PrintException()
                print(error)
        finally:
                if conn is not None:
                    conn.close()
            
        data = {'res_check': res_check, 'data': {'Total_Print_Quantity': res_data1[0], 'Article_Count': res_data1[1], 'Total_Printed_Quantity': res_data2[0],
                    'Printed_Articles_Count': res_data2[1], 'Printed_Quantity_(TM)': res_data3[0], 'Printed_Articles_(TM)': res_data3[1]}}
        # print(data)
        # print('machine: ', machine)
            
        if len(orders_data1) == 1 and orders_data1[0] == 'Printed':
                await asyncio.to_thread(update_portal_printing, pi_number)
                await asyncio.to_thread(update_local_completed, pi_number)

        return data


@app.post("/api/Printing_API/logout")
async def  user_logout(username: str):
    today = datetime.today()
    log_out_time = today.strftime("%Y-%m-%d %H:%M:%S")
    updated_rows = await asyncio.to_thread(logOut_func, username)
    if updated_rows > 0:
        LOG_DETAILS = f'{username} logged out at {log_out_time}'
        await asyncio.to_thread(save_log, f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        return {"message": "User LogOut successfully!!!"}
    else:
        raise HTTPException(status_code=404, detail="Something went wrong!!!")
    
@app.post("/api/Printing_api/logs")
async def logs(
    software: str,
    type: str,
    details: str,
    order_id: Optional[str] = None
):
    try:
        # print('insert_data',software, type, details, order_id)
        await asyncio.to_thread(save_log, software, type, details, order_id)
        return {"message": "Log saved successfully!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save log: {str(e)}")

@app.post("/api/Printing_API/insert_fgcode")
async def insert_fgcode(data:List[FGCodeRequest]):
    try:
        for item in data:
            insert_fg_code(item)
        return {"status": "success", "detail": "FG Code(s) inserted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to insert FG code: {str(e)}")

@app.get("/app/printing_api/Get_fg_code")
async def get_fg_code(pi_number: str):
    # print('pi_number',pi_number)
    try:
        fg_code = await asyncio.to_thread(Get_fg_code, pi_number)
        return {"fg_code": fg_code or ""}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get fg code: {str(e)}")
    
@app.get("/app/printing_api/get_batch_qty")
async def get_batch_qty(pi_number: str,machine:str):
    brand_pi = pi_number.split('20')
    brand = brand_pi[0]
    # print(brand)
    # print('pi_number',pi_number,'machine',machine)
    try:
        batch_qty = await asyncio.to_thread(Get_Batch_Qty, brand, pi_number, machine)
        return {"batch_qty": batch_qty or ""}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get batch_quantity: {str(e)}")
    
# @app.get("/app/printing_api/Get_allocated_count")
# async def allocated_count(machine: str):
#     print('machine',machine)
#     try:
#         allocated_count = await asyncio.to_thread(allocated_count, machine)
#         return allocated_count
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Failed to get allocated count: {str(e)}")
    
if __name__ == "__main__":
    uvicorn.run(app, host='0.0.0.0', port=6009)
    