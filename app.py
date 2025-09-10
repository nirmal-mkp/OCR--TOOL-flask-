from flask import Flask, request, jsonify
import os
import io
import json
import time
import requests
import google.generativeai as genai
import tempfile
from collections import OrderedDict
from PyPDF2 import PdfReader
from flask import Response
from pdf2image import convert_from_bytes
from pytesseract import image_to_string
from PIL import Image
import random
from google.generativeai.types import content_types
import datetime
from datetime import datetime
import threading
from dotenv import load_dotenv

app = Flask(__name__)

# Load environment variables
load_dotenv()

# # vifin (demo keys)
# GOOGLE_API_KEYS_demo = ["AIzaSyDqngYJhKco-P9cePQ1_dfE_3NIVQCV7mc","AIzaSyCyWGLyfHrh3yYf1V_Ko_1uNVrvXJuUH4w","AIzaSyDjopU9ACaC7lTNbTc4KggQwWR8H3vgV4I"]

# # sr (local keys)
# GOOGLE_API_KEYS_local = ["AIzaSyAtSxWrGRTwPejmyj6QuaH7IpzqZzKJwBc","AIzaSyAOjzjx5Xn-_mnMiDhifPk8fqlW7aDiEt4","AIzaSyCbBFV001O4taXWYu01Vp-h_D07jShRvJ4"]

# Load API Keys
# vifin (demo keys)
GOOGLE_API_KEYS_demo = os.getenv("GOOGLE_API_KEYS_demo","").split(",")
# sr (local keys)
GOOGLE_API_KEYS_local = os.getenv("GOOGLE_API_KEYS_local","").split(",")

MODEL_1_5 = "gemini-2.5-flash"
# MODEL_1_5 = "models/gemini-2.5-pro"
MODEL_1_0 = "models/gemini-2.5-flash-lite-preview-06-17"
token_usage = {MODEL_1_5: 0, MODEL_1_0: 0}
TOKEN_LIMIT = 1_000_000

def load_prompt(filename):
    with open(filename, "r", encoding="utf-8") as f:
        return f.read()

def select_model():
    return MODEL_1_5 if token_usage[MODEL_1_5] < TOKEN_LIMIT else MODEL_1_0

MAX_RETRIES = 4
RETRY_DELAY = 2 # seconds
def process_with_gemini(pdf_bytes, system_prompt, user_prompt1, url_type):

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name

    try:
        for attempt in range(MAX_RETRIES):
            selected_key = ""
            if url_type == "demo":
                selected_key = random.choice(GOOGLE_API_KEYS_demo)
                ind = GOOGLE_API_KEYS_demo.index(selected_key)
                print(f"Using No.{ind+1} API KEY -- {selected_key} -- (Index {ind}) from GOOGLE_API_KEYS_demo")
            else:
                selected_key = random.choice(GOOGLE_API_KEYS_local)
                ind = GOOGLE_API_KEYS_local.index(selected_key)
                print(f"Using No.{ind+1} API Key -- {selected_key} -- (index {ind}) from GOOGLE_API_KEYS_local")
            # selected_key = random.choice(GOOGLE_API_KEYS_demo)
            # ind = GOOGLE_API_KEYS_demo.index(selected_key)
            # print(f"Using No.{ind+1} API Key -- {selected_key} -- (index {ind}) from GOOGLE_API_KEYS_demo")
            
            genai.configure(api_key=selected_key)
            model_name = select_model()
            model = genai.GenerativeModel(model_name)#,generation_config=MODEL_CONFIG)
            token_usage[model_name] += 5000  # estimate
            uploaded_file = genai.upload_file(path=tmp_path)
            try:
                # print("uploaded_file",uploaded_file)
                response = model.generate_content([system_prompt, user_prompt1, uploaded_file])
                # print("response",response)
                text = response.text.strip()
                # print("text",text)
                if text.startswith("```json"):
                    text = text.replace("```json", "").replace("```", "").strip()
                return json.loads(text)
            except Exception as e:
                err_str = str(e)
                print(f"Error in attempt {attempt+1}: {err_str}")
                if attempt < MAX_RETRIES - 1:  # retry on ANY error
                    print(f"[Retry {attempt+1}] Retrying in {RETRY_DELAY}s...")
                    time.sleep(RETRY_DELAY)
                    continue
                else:
                    print(f"Error during Gemini processing after {MAX_RETRIES} attempts:{err_str} selected_key=={selected_key}")
                    return (f"Error during Gemini processing after {MAX_RETRIES} attempts:{err_str} selected_key=={selected_key}")
    finally:
        os.remove(tmp_path)
''' 

`                                                Sending text to gemini                                     `


'''
# def process_with_gemini(text_content, model_name, system_prompt, user_prompt1):

#     model = genai.GenerativeModel(model_name,generation_config=MODEL_CONFIG)
    
#     # Combine the system prompt, user prompt, and extracted text
#     combined_prompt = f"{system_prompt}\n\n{user_prompt1}\n\nDocument Text:\n{json.dumps(text_content, indent=2)}"
#     for attempt in range(MAX_RETRIES):
#         try:
#             response = model.generate_content(
#                 [combined_prompt],
#                 stream=False
#             )
#             text = response.text.strip()
#             if text.startswith("```json"):
#                 text = text.replace("```json", "").replace("```", "").strip()
#             return json.loads(text)
#         except Exception as e:
#                 err_str = str(e)
#                 print(f"Error in attempt {attempt+1}: {err_str}")
#                 if attempt < MAX_RETRIES - 1:  # retry on ANY error
#                     print(f"[Retry {attempt+1}] Retrying in {RETRY_DELAY}s...")
#                     time.sleep(RETRY_DELAY)
#                     continue
#                 else:
#                     return {"error": f"Error during Gemini processing after {MAX_RETRIES} attempts: {err_str}"}
# def extract_text_pytesseract(pdf_bytes):
#     # Convert PDF to images (one per page)
#     images = convert_from_bytes(pdf_bytes)

#     page_texts = {}
#     for i, image in enumerate(images):
#         # OCR the image to extract text
#         text = image_to_string(image)
#         clean_text = text.replace("\n", " ").strip()
#         page_number = f"page_{i+1}"
#         page_texts[page_number] = clean_text
# #     print("extract_text_by_page_pytesseract",page_texts)
#     return page_texts

# def extract_text_by_page(pdf_bytes):
#     pdf_bytes = pdf_bytes
#     reader = PdfReader(io.BytesIO(pdf_bytes))
#     page_texts = {}
#     for i, page in enumerate(reader.pages):
#         text = page.extract_text() or ""
#         clean_text = text.replace("\n", " ").strip()
#         page_number = f"page_{i+1}"
#         page_texts[page_number] = clean_text
#     print("extract_text_by_page",page_texts)
#     for v in page_texts.values():
#         if v is None or isinstance(v, str) and( len(v) <= 500 or v.lower in ["","none","null"] ):
#             print("Using PyTesseract")
#             return extract_text_pytesseract(pdf_bytes)
#         else:
#             return page_texts

def is_float(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return value
def amount_rounder(amount):
    decimal_value = amount - int(amount)
    if decimal_value >= 0.5:
        return int(amount) + 1
    else:
        return int(amount)
def reformat_date(date_string):
    if date_string and isinstance(date_string, str):
        formats = [
            "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y",
            "%m/%d/%Y", "%m-%d-%Y", "%d %b %Y", "%d %B %Y",
            "%d-%b-%y"
        ]
        for fmt in formats:
            try:
                return datetime.strptime(date_string.strip(), fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return date_string.strip()
    return date_string

def is_valid(val):
    return val not in ["","none","null","None","Null",None]
convert_to_string = [
    "file","payer_name","payer_location","star_health_policy_no","star_health_claim_no", "medi_assist_maid_no","medi_assist_ccn", "medi_assist_insurer_claim_no","medi_assist_insurer_member_id", "icici_lombard_uhid","icici_lombard_al_no", "icici_lombatd_id_card_no", "icici_lombard_claim_no", "vidal_health_id_card_no",  "vidal_health_claim_no", "fhpl_insurer_id_of_patient", "fhpl_claim_no", "fhpl_policy_no", "paramount_health_id","paramount_ccn_no", "md_india_mdi_id_no", "md_india_ccn_no", "care_health_insurance_reference_id","care_health_insurance_claim_no", "health_insurance_tpa_uhid", "health_insurance_tpa_claim_no", "bajaj_id_card_no", "bajaj_claim_no", "volo_uhid","volo_claim_id", "niva_bupa_health_tpa_insurer_id", "niva_bupa_health_casheless_claim_no","hdfc_ergo_gen_id","hdfc_ergo_gen_cc_no","hdfc_ergo_gen_auth_date","raksha_id_card_no", "raksha_reference_no", "good_health_ghpl_id_no", "good_health_claim_no", "go_digit_pre_auth_id", "go_digit_pre_auth_claim_no", "heritage_id_card_no","heritage_ccn_no","future_generali_id_card_no", "future_generali_al_no_and_date", "health_india_id_card_no","health_india_ccn_no", "aaditiya_birla_policy_no","aaditiya_birla_claim_no", "ericson_insurance_tpa_id", "ericson_insurance_tpa_claim_no", "md_india_tncs_md_id_no", "md_india_ccn","safeway_id", "safeway_claim_no","chola_ms_help_id_card_no", "chola_ms_help_claim_no","universal_sompo_card_no", "universal_sompo_claim_no", "sbi_general_insurance_member_id_policy_no","sbi_general_insurance_claim_no","iffco_tokio_id_card_no", "iffco_tokio_auth_no", "tata_aig_member_uhid","tata_aig_claim_no","medsave_id_no", "medsave_file_no", "uhid", "al_no", "insurer_id_of_patient", "id_card_no", "amount_authorized","insurance_company", "Corporate_name","patient_type", "hospital_name", "hospital_location", "patient_name", "ip_number", "uhid_number", "date_of_admission", "date_of_discharge", "bill_number","bill_date", "gross_bill_amount","deduction_amount","cash_received", "mou_discount", "discount", "payable_by_other", "receipt_number","net_bill_amount", "amount_claimable","total_amount_claimed", "bill_received_date", "nm_np_value", "copay_amount", "rrr_value","others_value","advance_amount","refund_amount","excess_other_amount1", "excess_other_amount2", "short_collection_amount","approval_letter_page_start", "approval_letter_page_end","hospital_request_page_start", "hospital_request_page_end", "patient_id_page_start",  "patient_id_page_end","discharge_summary_page_start", "discharge_summary_page_end", "summary_bill_page_start", "summary_bill_page_end","detail_bill_page_start","detail_bill_page_end","inv_report_page_start","inv_report_page_end", "other1_claim_form_page_start", "other1_claim_form_page_end", "other2_sticker_page_start", "other2_sticker_page_end", "other3_receipt_page_start", "other3_receipt_page_end","total_number_of_sheets_page_start", "total_number_of_sheets_page_end", "total_number_of_sheets_pages", "enclosure_remarks","page_no_of_patient_type","page_no_of_Corporate_name"]

amount_keys_to_update =[
    "deduction_amount","cash_received","mou_discount","payable_by_other","net_bill_amount","nm_np_value","copay_amount","rrr_value","others_value","short_collection_amount","advance_amount","refund_amount","excess_other_amount1", "excess_other_amount2",]

def send_to_api(data, url_type,is_error=False):
    if is_error: # Error
        api_url ="https://checspro.vizzafintech.com/api/claim-status-update" if url_type =="live" else "https://checspro.tecdata.in/api/claim-status-update"
    else: # Result
        api_url = "https://checspro.vizzafintech.com/api/claim-ocr-add" if url_type == "live" else "https://checspro.tecdata.in/api/claim-ocr-add"
    print(f"Sending to API URL: {api_url}")
    
    headers = {"Content-Type": "application/json"}
    try:
        api_data = data.copy()
        # print("api_data1",api_data)
        # response = requests.post(api_url, json=api_data, headers=headers)
        response = requests.get(api_url, json=api_data, headers=headers, timeout=60)
        print("response",response)
        # For debugging
        status_code = response.status_code
        raw_text = response.text
        # Raise for 4xx/5xx
        response.raise_for_status()
        # Try parse JSON; if it fails, still return raw text
        try:
            api_response = response.json()
        except ValueError:
            api_response = {"message": raw_text}
            
        msg = (api_response.get("message") or "").lower()
        api_status = "success" if ("claim details added" in msg or "updated" in msg) else "unknown"

        return {
            "api_response": api_response,
            "api_status": api_status,
            "success": True,
            "http_status": status_code
        }
    except requests.exceptions.RequestException as e:
        return {"file":api_data.get("file"),
            "error": str(e),
            "api_status": "failed",
            "success": False}
full_json = {}
def pdf_process(body):
    global full_json
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    system_prompt = load_prompt(os.path.join(BASE_DIR, "system_prompt.txt"))
    user_prompt1 = load_prompt(os.path.join(BASE_DIR, "user_prompt1.txt"))
    # model_name = select_model()
    # model_name = MODEL_1_5
    results = []
    errors = []
    response_body = {}
    file_paths = body.get("file_paths", [])
    url_type = body.get("url", "")
    urls = []
    # print("print("",urls)1",urls)

    for path in file_paths:
        if url_type == "live":
            full_url = f"https://claim.blr1.digitaloceanspaces.com/live/cashless_claim/{path}"
        elif url_type == "demo":
            full_url = f"https://claim.blr1.digitaloceanspaces.com/demo/cashless_claim/{path}"
        else:
            full_url = path
        urls.append((full_url, path))  # store (url, path)
    # print("print("",urls)2",urls)

    if body.get("url") and url_type not in ["live", "demo"]:
        urls.append((body["url"], "uploaded_file.pdf"))  # fallback name

    for url, path in urls:
        print("full_url",url)
        if not url.strip() and not path.strip():
            # error_data = {
            #     "file": path,
            #     "error": "Empty File Path",
            #     "message": "Failed to process the file",
            #     "status": "Failed"
            # }
            error_data = {"error": "Empty File Path"}
            if url_type == "":
                results.append(error_data)
            # Send the error to API also
            if url_type:
                api_result = send_to_api(error_data, url_type, is_error=True)
                print("api_result",api_result)
                results.append(error_data)
            continue
        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            pdf_bytes = r.content
            # text_content = extract_text_by_page(pdf_bytes)
            # data = process_with_gemini(text_content, system_prompt, user_prompt1, url_type)
            data = process_with_gemini(pdf_bytes, system_prompt, user_prompt1, url_type)
            # print(data,"data")
            if data and "Error" not in data:
                # print("data",data)
                data["file"] = path
                # print(' data["file"] = path', data["file"])
                response_body = data if isinstance(data, dict) else {}
                # print("response_body1",response_body)
                value_list = []
                for key in convert_to_string:
                    value = response_body.get(key)
                    if value is not None and str(value).strip().lower() not in ["", "none", "null"]:
                        str_value = str(value).strip()
                        response_body[key] = str_value
                        amount_value = is_float(str_value)
                        if isinstance(amount_value, float):
                            rounder =  amount_rounder(amount_value)
                            response_body[key] = rounder
                # print("ok1")
                for key in amount_keys_to_update:
                    value = response_body.get(key)
                    if value:
                        value_list.append(value)
                # print("ok2")
                # print(value_list)
                # print(len(value_list),response_body.get("amount_authorized"),response_body.get("gross_bill_amount"),"response_body.get('ross_bill_amount')")
                if len(value_list) <= 0 and (response_body.get("amount_authorized") and response_body.get("gross_bill_amount")) not in ["none","None", "null", None, ""]:
                    response_body["payable_by_other"] = response_body.get("gross_bill_amount") - response_body.get("amount_authorized")
                # print('response_body["copay_amount"]1',response_body["copay_amount"])
                # print('response_body["nm_np_value"]2',response_body["nm_np_value"])
                # print("ok3")
                if response_body.get("copay_amount") in [0,None,"null"]:
                    response_body["nm_np_value"] = response_body.get("cash_received")
                    # print("ok4")
                    # print('response_body["nm_np_value"]3',response_body["nm_np_value"])
                else:
                    response_body["nm_np_value"] = None
                    # print("ok5")     
                response_body["bill_date"]=reformat_date(response_body.get("bill_date"))
                response_body["bill_received_date"]=reformat_date(response_body.get("bill_received_date"))
                response_body["date_of_discharge"]=reformat_date(response_body.get("date_of_discharge"))
                response_body["date_of_admission"]=reformat_date(response_body.get("date_of_admission"))
                response_body["future_generali_al_no_and_date"]=reformat_date(response_body.get("future_generali_al_no_and_date"))
                response_body["hdfc_ergo_gen_auth_date"]=reformat_date(response_body.get("hdfc_ergo_gen_auth_date"))
                # print("ok6")
                if "MGM" in response_body.get("hospital_name"):
                    response_body["others_value"] = None
                    # print("ok7")
                    if response_body.get("ip_number") and "MGMNM" not in str(response_body.get("ip_number")):
                        response_body["ip_number"] = "MGMNM"+str(response_body.get("ip_number"))
                        # print("ok8")
                    # print(response_body.get("uhid_number"),"uhid_number1")
                    if not response_body.get("uhid_number") and response_body.get("uhid"):
                        response_body["uhid_number"] = response_body.get("uhid")
                        # print(response_body.get("uhid_number"),"uhid_number2")
                    # print(response_body.get("uhid_number"),"uhid_number3")
                    if response_body.get("uhid_number") and "MGMNM" not in str(response_body.get("uhid_number")):
                        response_body["uhid_number"] = "MGMNM"+str(response_body.get("uhid_number"))
                        # print(response_body.get("uhid_number"),"uhid_number4")
                        # print("ok9")
                    if response_body.get("copay_amount") in [0,"null",None]:
                        response_body["cash_received"] = response_body.get("advance_amount")
                        response_body["nm_np_value"] = response_body.get("cash_received")
                        # print("ok10")
                        if response_body.get("refund_amount"):
                            response_body["cash_received"] = response_body.get("advance_amount") - response_body.get("refund_amount")
                            response_body["nm_np_value"] = response_body.get("cash_received")
                            # print("ok11")
                print('response_body.get("mou_discount")1',response_body.get("mou_discount"))
                print('response_body.get("discount")1',response_body.get("discount"))
                if "PROMED" in response_body.get("hospital_name"):
                    if response_body.get("discount") == response_body.get("mou_discount"):
                        response_body["mou_discount"] = response_body.get("mou_discount")
                        print('response_body.get("mou_discount")2',response_body.get("mou_discount"))
                # print("ok12")
                    
                # print('response_body["nm_np_value"]4',response_body["nm_np_value"])
                # print('response_body["nm_np_value"]4',response_body["nm_np_value"])
                # page_numbers = sorted(int(k.replace("page_","")) for k in page_data.keys())
                # response_body["total_number_of_sheets_page_start"] = page_numbers[0] if page_numbers else None
                # response_body["total_number_of_sheets_page_end"] = page_numbers[0-1] if page_numbers else None
                # response_body["total_number_of_sheets_pages"] = len(page_numbers)
                # print("response_body2",response_body)
                valid_items = {k:v for k, v in response_body.items() if is_valid(v)}
                # print("ok13")
                null_items =  {k:v for k, v in response_body.items() if not is_valid(v)}
                # print("ok14")
                if url_type == "":
                    full_json = {**valid_items, **null_items}
                else:
                    full_json = valid_items
                # print("ok15")
                # print("full_json1",full_json) # single qoutes
                # json_response = json.dumps(full_json) # it convert to string
                # print("json_response",json_response) # double quotes
                if url_type == "":
                    results.append(full_json)
                if url_type:
                    api_result = send_to_api(full_json, url_type,is_error=False)
                    print("api_result",api_result)
                    results.append(api_result)
            else:
                error_message = data
                # error_data = {
                #     "file": path,
                #     "message": "Failed to Process the file",
                #     "error": data,
                #     "status": "failed"
                # }
                error_data = {"error": data}
                if url_type == "":
                    results.append(error_data)
                if url_type:
                    api_result = send_to_api(error_data, url_type,is_error=True)
                    print("api_result",api_result)
                    results.append(error_data)

        except Exception as e:
            error_message = "Failed to Process the file"
            # error_data = {
            #     "file": path,
            #     "message": error_message,
            #     "error": str(e),
            #     "status": "failed"
            # }
            error_data = {"error": str(e)}
            if url_type == "":
                results.append(error_data)
            # Send the error to API also
            if url_type:
                api_result = send_to_api(error_data, url_type, is_error=True)
                print("api_result",api_result)
                results.append(error_data)
    
    json_response =",\n".join([json.dumps(j, indent=2) for j in results])
    # print("json_response===", json_response)
    return app.response_class(response=json_response, status=200, mimetype='application/json')

@app.route("/demo", methods=["POST"])
def upload_pdf():
    body = request.get_json()
    if not body:
        # error_path_or_file = jsonify({"error": "No PDF file or URLs provided"}), 400
        # send_to_api({"error": "No PDF file or URLs provided"}, is_error=True)
        return jsonify({"Status": "Error", "Message": "No JSON Data Found"}), 400
    background_process_message = {
        "Status": "Checking PDF and URL Type in demo",
        "Message": "Processing The PDF In Background"
    }
    # threading.Thread(target=pdf_process,args=(body,)).start()
    
    # return jsonify(background_process_message)
    return pdf_process(body)

if __name__ == "__main__":
    # app.run(host="0.0.0.0", port=8114, debug=True)
    app.run(host="0.0.0.0", port=8088, debug=True)
    