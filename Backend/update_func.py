from datetime import datetime, date
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional
from config import config
import hashlib
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
import linecache
import sys
import re

SOFTWARE = "API EPC GENERATOR"
VERSION = '1.0.0'
VERSION_CODE = 1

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

# planned_production_date::date <= '{plan_date}'::date AND
def getPINumbers(machine, plan_date, factory_location=None):
    results = []
    if factory_location:
        if factory_location == 'Head Office':
            location_condition = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            location_condition = f" AND factory_location = '{factory_location}'"
    else:
        location_condition = ""
    if machine not in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
        query = f"""SELECT DISTINCT brand, pi_number, order_status, planned_production_date,epcstatus FROM production_plan WHERE planned_machine = '{machine}' AND STATUS = 'ACTIVE'{location_condition} 
                AND (order_status = 'To-be-Printed' or order_status = 'To-Print') ORDER BY order_status DESC"""
    else:
        query = f"""SELECT DISTINCT brand, pi_number, order_status, planned_production_date,epcstatus,planned_production_qty,expecteddeliverydate FROM production_plan WHERE planned_machine = '{machine}' AND STATUS = 'ACTIVE'{location_condition} 
                AND (order_status = 'To-be-Printed' or order_status = 'To-Print') ORDER BY order_status DESC"""
    print(query)
        
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        cur.close()
        if len(rows)>0:
            res = [{'brand': brand_dict.get(i[0]), 'pi_number': i[1], 'status': i[2], 'dateTime': i[3],'epcstatus':i[4],'planned_qty':i[5] if len(i) > 6 else None,'expected_delivery_date':i[6] if len(i) > 6 else None} for i in rows]
            results.extend(res)
        return results
        
    except:
        PrintException()
    finally:
        if conn is not None:
            conn.close()


def determine_shift(date):
    dt = datetime.strptime(date, '%Y-%m-%d %H:%M')
    hour = dt.hour

    if 7 <= hour < 15:
        return 'First'
    elif 15 <= hour < 23:
        return 'Second'
    else:
        return 'Third'
    

def get_distinct_ean(pi_number, machine, factory_location=None):
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        loc_cond = ""
        if factory_location:
            if factory_location == 'Head Office':
                loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
            else:
                loc_cond = f" AND factory_location = '{factory_location}'"
        sql = f"""SELECT DISTINCT ean_number FROM public.production_plan WHERE pi_number = '{pi_number}' AND planned_machine = '{machine}' AND STATUS = 'ACTIVE' AND (order_status='To-be-Printed' or order_status='To-Print'){loc_cond}"""
        # print(sql)
        cur.execute(sql)
        row = cur.fetchall()
        res = [str(int(i[0])) for i in row]
        cur.close()
        return res
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def get_ean_today(pi_number, machine, factory_location=None):
    today = datetime.today()
    formatted_date = today.strftime("%Y-%m-%d")
    plan_date = formatted_date
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        loc_cond = ""
        if factory_location:
            if factory_location == 'Head Office':
                loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
            else:
                loc_cond = f" AND factory_location = '{factory_location}'"
        sql = f"""SELECT DISTINCT ean_number FROM public.production_plan WHERE pi_number = '{pi_number}' AND planned_machine = '{machine}' AND STATUS = 'ACTIVE' AND (order_status='To-be-Printed' or order_status='To-Print'){loc_cond}"""
        cur.execute(sql)
        row = cur.fetchall()
        res = [str(int(i[0])) for i in row]
        cur.close()
        return res
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def get_po_today(pi_number, machine, factory_location=None):
    today = datetime.today()
    formatted_date = today.strftime("%Y-%m-%d")
    plan_date = formatted_date
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        loc_cond = ""
        if factory_location:
            if factory_location == 'Head Office':
                loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
            else:
                loc_cond = f" AND factory_location = '{factory_location}'"
        sql = f"""SELECT DISTINCT purchorder FROM public.production_plan WHERE pi_number = '{pi_number}' AND planned_machine = '{machine}' AND STATUS = 'ACTIVE' AND (order_status='To-be-Printed' or order_status='To-Print'){loc_cond}"""
        cur.execute(sql)
        row = cur.fetchall()
        res = [str(int(i[0])) for i in row]
        cur.close()
        return res
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


# pi details
def get_pi_details_1(brand, pi_number, machine):
    print (brand,pi_number,machine)
    if brand == 'TT':
        query = f"""SELECT purchorder, ean_number, status, quantity, size, stylecolor, 0 bad_quantity FROM tbltatatagidorder WHERE (status='To-be-Printed' or status='To-Print') AND CAST(quantity AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY article"""
    elif brand == 'GC':
        query = f"""SELECT po_number, ean_number, status, po_tot_qty,  descr,size_1,standard_size, 0 bad_quantity FROM public.tbl_go_green_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine ='{machine}' ORDER BY article_number"""
    elif brand == 'CC':
        query = f"""SELECT ean_number, status, po_tot_qty, category5, desc3, 0 bad_quantity FROM tbl_crimson_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'SU':
        query = f"""SELECT ean_number, status, quantity, size_m, colour, 0 bad_quantity FROM styleu_tagit_orders WHERE (status='To-be-Printed' or status='To-Print') AND CAST(quantity AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'BH':
        query = f"""SELECT ean_number, status, po_tot_qty, size, item_category, 0 bad_quantity FROM tbl_bighello_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'BL':
        query = f"""SELECT ean_number, status, po_tot_qty, product_description, scan_code, 0 bad_quantity FROM tbl_blazo_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'WEL':
        query = f"""SELECT ean_number, status, quantity, artim_art_no, so_no, 0 bad_quantity FROM welspun_tagid_orders WHERE (status='To-be-Printed' or status='To-Print') AND CAST(quantity AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY so_no"""
    elif brand == 'TRI':
        query = f"""SELECT ean_number, status, quantity, material, stock_segment, 0 bad_quantity FROM trident_tagid_orders WHERE (status='To-be-Printed' or status='To-Print') AND CAST(quantity AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'NV':
        query = f"""SELECT ean_number, status, po_tot_qty, product_description, 0 bad_quantity FROM tbl_navneet_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'BHG':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_bhg_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'ALOK':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_alok_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'HP':
        query = f"""SELECT ean_number, status, po_tot_qty, product_description, 0 bad_quantity FROM tbl_hindustan_pencil_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'ZE':
        query = f"""SELECT ean_number, status, po_tot_qty, shade_name, pack_name, 0 bad_quantity FROM tbl_zecode_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'ME':
        query = f"""SELECT ean_number, status, po_tot_qty, article_number, purch_order, 0 bad_quantity FROM tbl_metro_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'IH':
        query = f"""SELECT ean_number, status, po_tot_qty, size_1, colour, 0 bad_quantity FROM public.tbl_ihome_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine ='{machine}' ORDER BY article_number"""
    elif brand == 'CG':
        query = f"""SELECT ean_number, status, po_tot_qty, size, color, 0 bad_quantity FROM public.tbl_creative_garments_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine ='{machine}' ORDER BY article_number"""
    elif brand == 'SN':
        query = f"""SELECT ean_number, status, po_tot_qty, size, color, 0 bad_quantity FROM public.tbl_snitch_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine ='{machine}' ORDER BY article_number"""
    elif brand =='FP':
        query = f"""SELECT ean_number, status, po_tot_qty,size, 0 bad_quantity FROM tbl_focus_prints_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""
    elif brand =='ZL':
        query = f"""SELECT ean_number, status, po_tot_qty,size, 0 bad_quantity FROM tbl_zeel_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""
    elif brand =='SH':
        query = f"""SELECT ean_number, status, po_tot_qty,item_description,colour_description, 0 bad_quantity FROM tbl_sheridan_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""
    elif brand =='MN':
        query = f"""SELECT ean_number, status, po_tot_qty,category1, 0 bad_quantity FROM tbl_manaca_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""
    elif brand =='CL':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_continuity_label_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""
    elif brand =='RR':
        query = f"""SELECT ean_number, status, po_tot_qty, size, color, 0 bad_quantity FROM tbl_rare_rabbit_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""        
    elif brand =='BR':
        query = f"""SELECT ean_number, status, po_tot_qty, standard_size, color, 0 bad_quantity FROM tbl_bear_house_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""        
    elif brand =='TG':
        query = f"""SELECT ean_number, status, po_tot_qty, standard_size, color, 0 bad_quantity FROM tbl_tiny_girl_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""        
    elif brand =='RL':
        query = f"""SELECT ean_number, status, po_tot_qty, size, colour, 0 bad_quantity FROM tbl_reliance_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""        
    elif brand =='HT':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_hartex_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""        
    elif brand =='TS':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_technosport_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""        
    elif brand =='MF':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_maxfashions_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""        
    elif brand =='AR':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_aramya_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""        
    elif brand in ['CP_AV', 'CP_BRAHMA', 'CP_OZ']:
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_continuity_printer_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}'"""
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        cur.close()
        return rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def get_pi_details_2(brand, pi_number, machine):
    ean_list = get_ean_today(pi_number, machine)
    eanList = str(ean_list).replace('[', '').replace(']', '')
    # print(eanList)
    if brand == 'TT':
        po_list = get_po_today(pi_number, machine)
        poList = str(po_list).replace('[', '').replace(']', '')
        query = f"""SELECT purchorder, ean_number, status, quantity, size, stylecolor, 0 bad_quantity FROM tbltatatagidorder WHERE (status='To-be-Printed' or status='To-Print') AND CAST(quantity AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND purchorder IN ({poList}) AND machine = '{machine}' ORDER BY article"""
    elif brand == 'GC':
        po_list = get_po_today(pi_number, machine)
        poList = str(po_list).replace('[', '').replace(']', '')
        query = f"""SELECT po_number, ean_number, status, po_tot_qty, descr,size_1,standard_size, 0 bad_quantity FROM public.tbl_go_green_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND po_number IN ({poList}) AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'WEL':
        po_list = get_po_today(pi_number, machine)
        poList = str(po_list).replace('[', '').replace(']', '')
        query = f"""SELECT ean_number, status, quantity, artim_art_no, so_no, 0 bad_quantity FROM welspun_tagid_orders WHERE (status='To-be-Printed' or status='To-Print') AND CAST(quantity AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND so_no IN ({poList}) AND machine = '{machine}' ORDER BY so_no"""
    elif brand == 'TRI':
        po_list = get_po_today(pi_number, machine)
        poList = str(po_list).replace('[', '').replace(']', '')
        query = f"""SELECT ean_number, status, quantity, material, stock_segment, 0 bad_quantity FROM trident_tagid_orders WHERE (status='To-be-Printed' or status='To-Print') AND CAST(quantity AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND stock_segment IN ({poList}) AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'CC':
        query = f"""SELECT ean_number, status, po_tot_qty, category5, desc3, 0 bad_quantity FROM tbl_crimson_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'SU':
        query = f"""SELECT ean_number, status, quantity, size_m, colour, 0 bad_quantity FROM styleu_tagit_orders WHERE (status='To-be-Printed' or status='To-Print') AND CAST(quantity AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'BH':
        query = f"""SELECT ean_number, status, po_tot_qty, size, item_category, 0 bad_quantity FROM tbl_bighello_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'BL':
        query = f"""SELECT ean_number, status, po_tot_qty, product_description, scan_code, 0 bad_quantity FROM tbl_blazo_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'NV':
        query = f"""SELECT ean_number, status, po_tot_qty, product_description, 0 bad_quantity FROM tbl_navneet_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'BHG':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_bhg_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'ALOK':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_alok_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'HP':
        query = f"""SELECT ean_number, status, po_tot_qty, product_description, 0 bad_quantity FROM tbl_hindustan_pencil_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY article_number"""
    elif brand == 'ZE':
        query = f"""SELECT ean_number, status, po_tot_qty, shade_name, pack_name, 0 bad_quantity FROM tbl_zecode_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'ME':
        query = f"""SELECT ean_number, status, po_tot_qty, article_number, purch_order, 0 bad_quantity FROM tbl_metro_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'IH':
        query = f"""SELECT ean_number, status, po_tot_qty, size_1, colour, 0 bad_quantity FROM public.tbl_ihome_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}'AND ean_number IN ({eanList}) AND machine ='{machine}' ORDER BY article_number"""
    elif brand == 'CG':
        query = f"""SELECT ean_number, status, po_tot_qty, size, color, 0 bad_quantity FROM public.tbl_creative_garments_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}'AND ean_number IN ({eanList}) AND machine ='{machine}' ORDER BY article_number"""
    elif brand == 'SN':
        query = f"""SELECT ean_number, status, po_tot_qty, size, color, 0 bad_quantity FROM public.tbl_snitch_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}'AND ean_number IN ({eanList}) AND machine ='{machine}' ORDER BY article_number"""
    elif brand == 'FP':
        query = f"""SELECT ean_number, status, po_tot_qty, size, 0 bad_quantity FROM public.tbl_focus_prints_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}'AND ean_number IN ({eanList}) AND machine ='{machine}' ORDER BY article_number"""
    elif brand == 'ZL':
        query = f"""SELECT ean_number, status, po_tot_qty, size, 0 bad_quantity FROM public.tbl_zeel_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}'AND ean_number IN ({eanList}) AND machine ='{machine}' ORDER BY article_number"""
    elif brand == 'SH':
        query = f"""SELECT ean_number, status, po_tot_qty,item_description,colour_description, 0 bad_quantity FROM public.tbl_sheridan_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}'AND ean_number IN ({eanList}) AND machine ='{machine}' ORDER BY ean_number"""
    elif brand == 'MN':
        query = f"""SELECT ean_number, status, po_tot_qty,category1,colour, 0 bad_quantity FROM public.tbl_manaca_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}'AND ean_number IN ({eanList}) AND machine ='{machine}' ORDER BY ean_number"""
    elif brand == 'CL':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_continuity_label_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""
    elif brand == 'RR':
        query = f"""SELECT ean_number, status, po_tot_qty, size, color, 0 bad_quantity FROM tbl_rare_rabbit_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""    
    elif brand == 'BR':
        query = f"""SELECT ean_number, status, po_tot_qty, standard_size, color, 0 bad_quantity FROM tbl_bear_house_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""    
    elif brand == 'TG':
        query = f"""SELECT ean_number, status, po_tot_qty, standard_size, color, 0 bad_quantity FROM tbl_tiny_girl_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""    
    elif brand == 'RL':
        query = f"""SELECT ean_number, status, po_tot_qty, size, colour, 0 bad_quantity FROM tbl_reliance_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""    
    elif brand == 'HT':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_hartex_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""    
    elif brand == 'TS':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_technosport_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""    
    elif brand == 'MF':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_maxfashions_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""    
    elif brand == 'AR':
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_aramya_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}' ORDER BY ean_number"""    
    elif brand in ['CP_AV', 'CP_BRAHMA', 'CP_OZ']:
        query = f"""SELECT ean_number, status, po_tot_qty, 0 bad_quantity FROM tbl_continuity_printer_tagid_order WHERE (status='To-be-Printed' or status='To-Print') AND CAST(po_tot_qty AS integer) > 0 AND pi_number ='{pi_number}' AND ean_number IN ({eanList}) AND machine = '{machine}'"""
    print(query)   
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        print(rows[0])
        cur.close()
        return rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def get_pi_details_3(brand, pi_number, machine):
    if brand == 'TT':
        query = f"""SELECT o.purchorder, o.ean_number, p.order_status, o.quantity, o.size, o.stylecolor, 0 bad_quantity FROM tbltatatagidorder o, production_plan p WHERE CAST(o.quantity AS integer) > 0  AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.article"""
    elif brand == 'GC':
        query = f"""SELECT o.po_number, o.ean_number, p.order_status, o.po_tot_qty, o.descr,o.size_1,o.standard_size, 0 bad_quantity FROM public.tbl_go_green_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'CC':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.category5, o.desc3, 0 bad_quantity FROM tbl_crimson_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.article_number"""
    elif brand == 'SU':
        query = f"""SELECT o.ean_number, p.order_status, o.quantity, o.size_m, o.colour, 0 bad_quantity FROM styleu_tagit_orders o, production_plan p WHERE CAST(o.quantity AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.article_number"""
    elif brand == 'BH':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.size, o.item_category, 0 bad_quantity FROM tbl_bighello_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.article_number"""
    elif brand == 'BL':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.product_description, o.scan_code, 0 bad_quantity FROM tbl_blazo_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.article_number"""
    elif brand == 'WEL':
        query = f"""SELECT o.ean_number, p.order_status, o.quantity, o.so_no, o.artim_art_no, 0 bad_quantity FROM welspun_tagid_orders o, production_plan p WHERE CAST(o.quantity AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.so_no"""
    elif brand == 'TRI':
        query = f"""SELECT o.ean_number, p.order_status, o.quantity, o.material, o.stock_segment, 0 bad_quantity FROM trident_tagid_orders o, production_plan p WHERE CAST(o.quantity AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'NV':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.product_description, 0 bad_quantity FROM tbl_navneet_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.article_number"""
    elif brand == 'BHG':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM tbl_bhg_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.article_number"""
    elif brand == 'ALOK':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM tbl_alok_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'HP':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.product_description, 0 bad_quantity FROM tbl_hindustan_pencil_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.article_number"""
    elif brand == 'ZE':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.shade_name, o.pack_name, 0 bad_quantity FROM tbl_zecode_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'ME':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.article_number, o.purch_order, 0 bad_quantity FROM tbl_metro_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'IH':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.size_1, o.colour, 0 bad_quantity FROM public.tbl_ihome_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'CG':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.size, o.color, 0 bad_quantity FROM public.tbl_creative_garments_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'SN':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.size, o.color, 0 bad_quantity FROM public.tbl_snitch_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'FP':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.size, 0 bad_quantity FROM public.tbl_focus_prints_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'ZL':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, o.size, 0 bad_quantity FROM public.tbl_zeel_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'SH':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty,o.item_description,o.colour_description, 0 bad_quantity FROM public.tbl_sheridan_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'MN':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM public.tbl_manaca_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'CL':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM public.tbl_continuity_label_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'RR':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, size, color, 0 bad_quantity FROM public.tbl_rare_rabbit_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'BR':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, standard_size, color, 0 bad_quantity FROM public.tbl_bear_house_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'TG':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, standard_size, color, 0 bad_quantity FROM public.tbl_tiny_girl_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'RL':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, size, colour, 0 bad_quantity FROM public.tbl_reliance_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'HT':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM public.tbl_hartex_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'TS':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM public.tbl_technosport_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'MF':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM public.tbl_maxfashions_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand == 'AR':
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM public.tbl_aramya_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    elif brand in ['CP_AV', 'CP_BRAHMA', 'CP_OZ']:
        query = f"""SELECT o.ean_number, p.order_status, o.po_tot_qty, 0 bad_quantity FROM tbl_continuity_printer_tagid_order o, production_plan p WHERE CAST(o.po_tot_qty AS integer) > 0 AND o.pi_number ='{pi_number}' AND o.machine = '{machine}' AND o.pi_number=p.pi_number AND p.status='ACTIVE' AND p.order_status != 'Printed' ORDER BY o.ean_number"""
    print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        cur.close()
        return rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

# function to check if production qty matches order qty 
def getQtyCheck(brand, machine, pi_number, ean_number, purch_order):
    tbl_orders = orders_Dict.get(brand)
    tbl_details = orders_Details_Dict.get(brand)
    ean_no = str(ean_number).replace('[','').replace(']','')
    purchorder = str(purch_order).replace('[','').replace(']','')
    
    if machine in ['PL', 'CLS', 'SIM', 'SIM2', 'SIM3', 'RIM', 'Sim200-BD']:
        if brand in ['SU', 'WEL', 'TRI', 'TT']:
            query1 = f"SELECT SUM(CAST(quantity AS integer)) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND machine='{machine}'"
        else:
            query1 = f"SELECT SUM(CAST(po_tot_qty AS integer)) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND machine='{machine}'"
        if 'SIM' in machine:
            machine = 'SIM'
        query2 = f"""SELECT COUNT(*) FROM production_epc_log_data WHERE pi_number='{pi_number}' AND machine LIKE '%{machine}%'"""
        
    else:
        if brand in ['TT']:
            query1 = f"SELECT SUM(CAST(quantity AS integer)) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND machine='{machine}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder})"
        elif brand in ['GC']:
            query1 = f"SELECT SUM(CAST(po_tot_qty AS integer)) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND machine='{machine}' AND ean_number IN ({ean_no}) AND po_number IN ({purchorder})"
        elif brand == 'TRI':
            query2 = f"""SELECT SUM(CAST(quantity AS integer)) FROM {tbl_orders} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder})"""
        elif brand == 'WEL':
            query2 = f"""SELECT SUM(CAST(quantity AS integer)) FROM {tbl_orders} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder})"""
        elif brand == 'SU':
            query1 = f"SELECT SUM(CAST(quantity AS integer)) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND machine='{machine}' AND ean_number IN ({ean_no})"
        else:
            query1 = f"SELECT SUM(CAST(po_tot_qty AS integer)) FROM {tbl_orders} WHERE pi_number = '{pi_number}' AND machine='{machine}' AND ean_number IN ({ean_no})"
        if brand == 'TT':
            query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder})"""
        elif brand == 'GC':
            query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND po_number IN ({purchorder})"""
        elif brand == 'TRI':
            query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder})"""
        elif brand == 'WEL':
            query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder})"""
        else:
            query2 = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}' AND machine='{machine}' AND production_done='Done' AND ean_number IN ({ean_no})"""
    # print(query1)
    # print(query2)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query1)
        result1 = cur.fetchone()
        cur.execute(query2)
        result2 = cur.fetchone()
        cur.close()
        if result1 is not None:
            result1 = result1[0]
        if result2 is not None:
            result2 = result2[0]
        # print('order_qty: ', result1, 'prod_qty: ', result2, 'diff: ', result1-result2)
        res = {'order_qty': result1, 'prod_qty': result2, 'diff': result1-result2}
        return res

    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


# update order and details table 
def update_orders_tbl(brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder, fg_code=None):
    if isinstance(fg_code, list):
        fg_code = fg_code[0] if len(fg_code) > 0 else None
    if fg_code == "" or fg_code == "None":
        fg_code = None

    fg_clause = f", production_fg_code='{fg_code}'" if fg_code else ""

    if brand in ['TT']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updatedon='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['GC']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updated_at='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND po_number IN ({purchorder}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['TRI']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updated_at='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['WEL']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updated_at='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['SU']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updatedon='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['HP', 'NV', 'HP', 'BHG', 'BL', 'CP_AV', 'CP_BRAHMA', 'CP_OZ', 'ALOK', 'CC', 'BH', 'ZE','IH','CG','FP','SN','SH','MN','CL','RR','RL','HT','ZL','BR','TG','TS','MF','AR']:
        query_orders = f"""UPDATE {tbl_orders} SET status='Printed', updated_at ='{updated_on}'{fg_clause} WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND status='To-Print' AND machine='{machine}'"""
               
    # print(query_orders)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query_orders)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def update_details_tbl(brand, tbl_orders_details, updated_on, pi_number, ean_no, machine, purchorder):
    if brand in ['TT']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updatedon='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['GC']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updated_at='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND po_number IN ({purchorder}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['TRI']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updated_at='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['WEL']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updated_at='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['SU']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updatedon='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND status='To-Print' AND machine='{machine}'"""
    elif brand in ['HP', 'NV', 'HP', 'BHG', 'BL', 'CP_AV', 'CP_BRAHMA', 'CP_OZ', 'ALOK', 'CC', 'BH', 'ZE','IH','CG','FP','SN','SH','MN','CL','RR','RL','HT','ZL','BR','TG','TS','MF','AR']:
        query_details = f"""UPDATE {tbl_orders_details} SET status='Printed', updated_at='{updated_on}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND status='To-Print' AND machine='{machine}'"""
            
    # print(query_details)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query_details)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def Update_Prouduction_For_plclssim(brand, tbl_orders, updated_on, pi_number, ean_no, machine, purchorder, fg_code=None):
    if isinstance(fg_code, list):
        fg_code = fg_code[0] if len(fg_code) > 0 else None
    if fg_code == "" or fg_code == "None" or fg_code is None:
        return 0

    if brand in ['TT']:
        query_orders = f"""UPDATE {tbl_orders} SET production_fg_code='{fg_code}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND purchorder IN ({purchorder}) AND machine='{machine}'"""
    elif brand in ['GC']:
        query_orders = f"""UPDATE {tbl_orders} SET production_fg_code='{fg_code}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND po_number IN ({purchorder}) AND machine='{machine}'"""
    elif brand in ['TRI']:
        query_orders = f"""UPDATE {tbl_orders} SET production_fg_code='{fg_code}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND stock_segment IN ({purchorder}) AND machine='{machine}'"""
    elif brand in ['WEL']:
        query_orders = f"""UPDATE {tbl_orders} SET production_fg_code='{fg_code}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND so_no IN ({purchorder}) AND machine='{machine}'"""
    elif brand in ['SU']:
        query_orders = f"""UPDATE {tbl_orders} SET production_fg_code='{fg_code}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND machine='{machine}'"""
    elif brand in ['HP', 'NV', 'HP', 'BHG', 'BL', 'CP_AV', 'CP_BRAHMA', 'CP_OZ', 'ALOK', 'CC', 'BH', 'ZE','IH','CG','FP','SN','SH','MN','CL','RR','RL','HT','ZL','BR','TG','TS','MF','AR']:
        query_orders = f"""UPDATE {tbl_orders} SET production_fg_code='{fg_code}' WHERE pi_number='{pi_number}' AND ean_number IN ({ean_no}) AND machine='{machine}'"""
               
    # print(query_orders)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query_orders)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

# distinct status from orders table
def get_distinct_status(tbl_orders, pi_number, machine):
    query = f"""SELECT DISTINCT status FROM {tbl_orders} WHERE pi_number='{pi_number}' and machine='{machine}'"""
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        cur.close()
        return rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

# distinct ean number from production plan
def get_distinct_eanno(pi_number, machine, factory_location=None):
    loc_cond = ""
    if factory_location:
        if factory_location == 'Head Office':
            loc_cond = " AND (factory_location = 'Head Office' OR factory_location IS NULL)"
        else:
            loc_cond = f" AND factory_location = '{factory_location}'"
    query = f"""SELECT DISTINCT ean_number FROM production_plan WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND STATUS = 'ACTIVE'{loc_cond}"""
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        res = [i[0] for i in rows]
        cur.close()
        return res
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


# update func in epc generation
def update_order_status(conn, brand, pi_number, ean_number, machine, purch_order,fetched_data):
    tbl_orders = orders_Dict.get(brand)
    allocated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # print('insert data ',brand, pi_number, ean_number, machine, purch_order, fg_code,fetched_data)
    if brand in ['TT']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND purchorder='{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['GC']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND po_number='{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['WEL']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND so_no='{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['TRI']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND stock_segment='{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['SU', 'CC', 'BH', 'ZE', 'ME']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['WEL', 'HP', 'NV', 'HP', 'BHG', 'BL', 'CP_AV', 'CP_BRAHMA', 'CP_OZ', 'ALOK','IH','CG','FP','SN','SH','MN','CL','RR','RL','HT','ZL','BR','TG','TS','MF','AR']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND ean_number='{ean_number}' AND machine='{machine}' AND status != 'Printed'"""
    print(sql_query_orders)
    # conn = None
    updated_rows = 0
    try:
        cur = conn.cursor()
        cur.execute(sql_query_orders)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    
    # fetched_data = get_distinct_eanno(pi_number, machine)
    if len(fetched_data)==1:  
        if len(fetched_data[0])>7:
            if brand in ['TT', 'TRI', 'GC', 'WEL']:
                sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND purchorder = '{purch_order}' AND STATUS = 'ACTIVE'"""
            else:
                sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND STATUS = 'ACTIVE'"""    
        else:
            sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND STATUS = 'ACTIVE'"""
    else:
        if brand in ['TT', 'TRI', 'GC', 'WEL']:
            sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND purchorder = '{purch_order}' AND STATUS = 'ACTIVE'"""
        else:
            sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND STATUS = 'ACTIVE'"""
    # print(sql_query)
    # conn = None
    updated_rows = 0
    try:
        cur = conn.cursor()
        cur.execute(sql_query)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        # return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    # print('Row updated successfully!!!')


def update_order_status_plclssim(brand, pi_number, machine):
    # brand_pi = pi_number.split('20')
    # brand = brand_pi[0]
    tbl_orders = orders_Dict.get(brand)
    allocated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-Print', allocatedon='{allocated_on}' WHERE pi_number='{pi_number}' AND machine='{machine}' AND status != 'Printed'"""
    # print(sql_query_orders)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql_query_orders)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()
    
    # fetched_data = get_distinct_eanno(pi_number, machine)
    sql_query = f"""UPDATE production_plan SET order_status='To-Print' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND STATUS = 'ACTIVE'"""
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql_query)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        # return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()
    print('Row updated successfully!!!')


def update_order_status_failed(pi_number, ean_number, machine, purch_order, fetched_data):
    brand_pi = pi_number.split('20')
    brand = brand_pi[0]
    tbl_orders = orders_Dict.get(brand)
    tbl_orders_details = orders_Details_Dict.get(brand)
    if brand in ['TT']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number} AND purchorder = '{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
        sql_query_details = f"""UPDATE {tbl_orders_details} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND purchorder = '{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['GC']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number} AND po_number = '{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
        sql_query_details = f"""UPDATE {tbl_orders_details} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND po_number = '{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['TRI']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND stock_segment = '{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
        sql_query_details = f"""UPDATE {tbl_orders_details} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND stock_segment = '{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['WEL']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND so_no = '{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
        sql_query_details = f"""UPDATE {tbl_orders_details} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND so_no = '{purch_order}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['SU', 'CC', 'BH', 'ZE', 'ME']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND machine='{machine}' AND status != 'Printed'"""
        sql_query_details = f"""UPDATE {tbl_orders_details} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND machine='{machine}' AND status != 'Printed'"""
    elif brand in ['HP', 'NV', 'HP', 'BHG', 'BL', 'CP_AV', 'CP_BRAHMA', 'CP_OZ', 'ALOK','IH','CG','FP','SN','SH','MN','CL','RR','RL','HT','ZL','BR','TG','TS','MF','AR']:
        sql_query_orders = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND machine='{machine}' AND status != 'Printed'"""
        sql_query_details = f"""UPDATE {tbl_orders_details} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND ean_number = '{ean_number}' AND machine='{machine}' AND status != 'Printed'"""
    
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql_query_orders)
        updated_rows1 = cur.rowcount
        conn.commit()
        cur.execute(sql_query_details)
        updated_rows2 = cur.rowcount
        conn.commit()
        cur.close()
        # return updated_rows1
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()
    
    # fetched_data = get_distinct_eanno(pi_number, machine)
    if len(fetched_data)==1:
        if len(fetched_data[0])>7:
            if brand in ['TT', 'TRI', 'GC', 'WEL']:
                sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND purchorder = '{purch_order}' AND STATUS = 'ACTIVE'"""
            else:
                sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND ean_number='{ean_number}' AND STATUS = 'ACTIVE'"""    
        else:
            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-be-Printed' AND STATUS = 'ACTIVE'"""
    else:
        if brand in ['TT', 'TRI', 'GC', 'WEL']:
            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number = '{ean_number}' AND purchorder = '{purch_order}' AND STATUS = 'ACTIVE'"""
        else:
            sql_query = f"""UPDATE production_plan SET order_status='To-be-Printed' WHERE pi_number='{pi_number}' AND planned_machine='{machine}' AND order_status='To-Print' AND ean_number = '{ean_number}' AND STATUS = 'ACTIVE'"""
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql_query)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        # return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()
    print('Row updated successfully!!!')


def save_log(SOFTWARE, VERSION, logType, logData):
    sql = """INSERT INTO public.logs(software, type, details, event_time) VALUES ('{PROGRAM} - {VER}', '{type}', '{data}', current_timestamp);""".format(PROGRAM=SOFTWARE, VER=VERSION, type=logType, data=logData)
    # print(sql)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


# check if epc's generated in details table
def get_details_count(brand, pi_number):
    tbl_details = orders_Details_Dict.get(brand)
    query = f"""SELECT COUNT(*) FROM {tbl_details} WHERE pi_number='{pi_number}'"""
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

def get_orders_count(brand, pi_number):
    tbl_orders = orders_Dict.get(brand)
    if brand in ['TT', 'SU', 'TRI', 'WEL']:
        query = f"""SELECT SUM(CAST(quantity AS INTEGER)) FROM {tbl_orders} WHERE pi_number='{pi_number}'"""
    else:
        query = f"""SELECT SUM(CAST(po_tot_qty AS INTEGER)) FROM {tbl_orders} WHERE pi_number='{pi_number}'"""
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()

# query to generate epc's
def update_order_tbl_epc(brand, pi_number):
    tbl_orders = orders_Dict.get(brand)
    query = f"""UPDATE {tbl_orders} SET pi_confirmed='YES', status='To-Print', artwork_confirmed='YES', epcstatus = Null, epcgeneratedon = Null
            WHERE pi_number = '{pi_number}' AND status != 'Printed'"""
    # print(query)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()


def update_machine(conn, customer, pi_no, ean_no, machine, operator, purch_order):
    # print('update ',customer, pi_no, ean_no, machine, operator, purch_order)

    allocated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if customer == 'TT':
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND purchorder='{purch_order}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderTable, operator=operator, purch_order=purch_order)
        sql2 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND purchorder='{purch_order}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderDetailsTable, operator=operator, purch_order=purch_order, allocated_on=allocated_on)
    elif customer == 'GC':
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND po_number='{purch_order}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderTable, operator=operator, purch_order=purch_order)
        sql2 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND po_number='{purch_order}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderDetailsTable, operator=operator, purch_order=purch_order, allocated_on=allocated_on)
    elif customer == 'TRI':
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND stock_segment='{purch_order}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderTable, operator=operator, purch_order=purch_order)
        sql2 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}'  WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND stock_segment='{purch_order}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderDetailsTable, operator=operator, purch_order=purch_order, allocated_on=allocated_on)
    elif customer == 'WEL':
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND so_no='{purch_order}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderTable, operator=operator, purch_order=purch_order)
        sql2 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}'  WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND so_no='{purch_order}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderDetailsTable, operator=operator, purch_order=purch_order, allocated_on=allocated_on)
    else:
        orderTable = orders_Dict.get(customer)
        orderDetailsTable = orders_Details_Dict.get(customer)
        sql1 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderTable, operator=operator)
        sql2 = """UPDATE {table} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}'  WHERE pi_number='{pi_no}' AND ean_number='{ean_no}' AND status != 'Printed'""".format(pi_no=pi_no, ean_no=ean_no, machine=machine, table=orderDetailsTable, operator=operator, allocated_on=allocated_on)
        
    # print(sql1)
    # print(sql2)
    # conn = None
    updated_rows = 0
    try:
        cur = conn.cursor()
        cur.execute(sql1)
        updated_rows = cur.rowcount
        conn.commit()
        cur.execute(sql2)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    
    except (Exception, psycopg2.DatabaseError) as error:
        # LOG_DETAILS = f'Error update_machine {pi_no} and Machine {machine} - {error}'
        # save_log(f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        PrintException()
        print(error)


def update_machine_plclssim(customer, pi_no, machine, operator):
    allocated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    orderTable = orders_Dict.get(customer)
    orderDetailsTable = orders_Details_Dict.get(customer)
    sql1 = f"""UPDATE {orderTable} SET  machine='{machine}', operator='{operator}' WHERE pi_number='{pi_no}' AND status != 'Printed'"""
    sql2 = f"""UPDATE {orderDetailsTable} SET status='To-Print', machine='{machine}', operator='{operator}', allocatedon='{allocated_on}' WHERE pi_number='{pi_no}' AND status != 'Printed'"""
        
    # print(sql1)
    # print(sql2)
    conn = None
    updated_rows = 0
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql1)
        updated_rows = cur.rowcount
        conn.commit()
        cur.execute(sql2)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
        return updated_rows
    
    except (Exception, psycopg2.DatabaseError) as error:
        LOG_DETAILS = f'Error update_machine {pi_no} and Machine {machine} - {error}'
        save_log(f'{SOFTWARE}-{VERSION}', 'INFO', LOG_DETAILS)
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close() 


def update_not_allocated(brand, pi_number):
    tbl_orders = orders_Dict.get(brand)
    orderDetailsTable = orders_Details_Dict.get(brand)
    query1 = f"""UPDATE {tbl_orders} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND status != 'Printed'"""
    query2 = f"""UPDATE {orderDetailsTable} SET status='To-be-Printed' WHERE pi_number='{pi_number}' AND status != 'Printed'"""
    # print(query1)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(query1)
        updated_rows = cur.rowcount
        conn.commit()
        cur.execute(query2)
        updated_rows = cur.rowcount
        conn.commit()
        cur.close()
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()
    return updated_rows

def Get_Batch_Qty(brand,pi_number,machine):
    # orderID = get_order_id(pi_number)
    tbl_details = orders_Details_Dict.get(brand)
    sql = f"""SELECT COUNT(*) AS batch_qty FROM {tbl_details} WHERE pi_number='{pi_number}' AND status='To-Print' AND machine='{machine}'"""
    # print(sql)
    conn = None
    try:
        params = config()
        conn = psycopg2.connect(**params)
        cur = conn.cursor()
        cur.execute(sql)
        row = cur.fetchone()
        cur.close()
        return row[0]
    except (Exception, psycopg2.DatabaseError) as error:
        PrintException()
        print(error)
    finally:
        if conn is not None:
            conn.close()