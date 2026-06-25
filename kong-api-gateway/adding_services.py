import requests
import os
from dotenv import load_dotenv
from google.cloud import secretmanager
import google.auth

kong_admin_url = "http://127.0.0.1:8001"
host_url = "35.222.55.148"
api_url = "http://10.128.0.12" # http://10.128.0.16 / http://10.128.0.11
# api_url = "http://host.docker.internal:8080" #Use this for local testing with docker
project_id = "sc-primaryworkspace" #seatcash-qa/seatcash-prod
# project_id = "seatcash-qa" #seatcash-qa/seatcash-prod

# load_dotenv("config.env") 
# stripe_secret_key = os.getenv("STRIPE_SECRET_KEY")
# ------------------------fetch from secret manager--------------------------------------

def get_secret():
    # Get current GCP project automatically
    credentials, project_id = google.auth.default()

    client = secretmanager.SecretManagerServiceClient()

    # name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"
    name = "projects/13860256308/secrets/stripe_secret_test/versions/latest"

    response = client.access_secret_version(
        request={"name": name}
    )

    return response.payload.data.decode("UTF-8")


stripe_secret_key = get_secret()



# ------------------------fetch from secret manager--------------------------------------
print("Stripe Secret Key:", stripe_secret_key)
# original code
service_list = [
                {'name': 'web_scfi_price', 'paths': '/scfi/price', 'service_path': '/scfi/price', 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False } }, 
                {'name': 'web_scfi_score', 'paths': '/scfi/score', 'service_path': '/scfi/score', 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False }}, 
                {'name': 'web_scfi_summary', 'paths': '/scfi/summary', 'service_path': '/scfi/summary', 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False }}, 
                {'name': 'web_scfi_trend', 'paths': '/scfi/trend', 'service_path': '/scfi/trend', 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False }}, 
                {'name': 'web_scfi_populardestinations', 'paths': '/scfi/popular_destinations', 'service_path': '/scfi/popular_destinations', 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False }}, 
                {'name': 'web_scfi_filters', 'paths': '/scfi/filter', 'service_path': '/scfi/filter', 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False }}, 
                {'name': 'web_scfi_dates', 'paths': '/scfi/date', 'service_path': '/scfi/date', 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False }}, 
                {'name': 'web_scpx_flights', 'paths': '/scpx/flights', 'service_path': '/scpx/flights', 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False } }, 
                {'name': 'web_scpx_trend', 'paths': '/scpx/trend', 'service_path': '/scfi/trend', 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False } }, 
                {'name': 'web_scpx_orders', 'paths': '/scpx/orders', 'service_path': '/scpx/orders', 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False }}, 
                {'name': 'web_scpx_populardestinations', 'paths': '/scpx/popular_destinations', 'service_path': '/scfi/popular_destinations', 'auth_plugin': {'user_id': False, 'stripe_role': False, 'no_auth': True }}, 
                {'name': 'web_scpx_refunds', 'paths': '/scpx/refunds', 'service_path': '/scpx/refunds', 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False }}, 
                {'name': 'web_scpx_offers', 'paths': '/scpx/offers', 'service_path': '/scpx/offers', 'auth_plugin': {'user_id': False, 'stripe_role': False, 'no_auth': True }}
                ]

# servicelist(test code for docker)
# service_list = [
#     {'name': 'web_scfi_price', 'paths': '/scfi/price', 'service_path': '/scfi/price', 'port': 8081, 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False}},
#     {'name': 'web_scfi_score', 'paths': '/scfi/score', 'service_path': '/scfi/score', 'port': 8082, 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False}},
#     {'name': 'web_scfi_summary', 'paths': '/scfi/summary', 'service_path': '/scfi/summary', 'port': 8083, 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False}},
#     {'name': 'web_scfi_trend', 'paths': '/scfi/trend', 'service_path': '/scfi/trend', 'port': 8085, 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False}},
#     {'name': 'web_scfi_populardestinations', 'paths': '/scfi/popular_destinations', 'service_path': '/scfi/popular_destinations', 'port': 8086, 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False}},
#     {'name': 'web_scfi_filters', 'paths': '/scfi/filter', 'service_path': '/scfi/filter', 'port': 8087, 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False}},
#     {'name': 'web_scfi_dates', 'paths': '/scfi/date', 'service_path': '/scfi/date', 'port': 8088, 'auth_plugin': {'user_id': True, 'stripe_role': True, 'no_auth': False}},
#     {'name': 'web_scpx_flights', 'paths': '/scpx/flights', 'service_path': '/scpx/flights', 'port': 8089, 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False}},
#     {'name': 'web_scpx_trend', 'paths': '/scpx/trend', 'service_path': '/scfi/trend', 'port': 8085, 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False}},
#     {'name': 'web_scpx_orders', 'paths': '/scpx/orders', 'service_path': '/scpx/orders', 'port': 8091, 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False}},
#     {'name': 'web_scpx_populardestinations', 'paths': '/scpx/popular_destinations', 'service_path': '/scfi/popular_destinations', 'port': 8086, 'auth_plugin': {'user_id': False, 'stripe_role': False, 'no_auth': True}},
#     {'name': 'web_scpx_refunds', 'paths': '/scpx/refunds', 'service_path': '/scpx/refunds', 'port': 8093, 'auth_plugin': {'user_id': True, 'stripe_role': False, 'no_auth': False}},
#     {'name': 'web_scpx_offers', 'paths': '/scpx/offers', 'service_path': '/scpx/offers', 'port': 8094, 'auth_plugin': {'user_id': False, 'stripe_role': False, 'no_auth': True}},
# ]



# ---------------------------------stripe function-------------------------------------------
# def get_stripe_lua(api_name, stripe_key):
#     return f"""
# local user_id = ngx.req.get_headers()["user-id"]
# if user_id then
#     local http = require "resty.http"
#     local httpc = http.new()
#     local res, err = httpc:request_uri("https://api.stripe.com/v1/billing/meter_events", {{
#         method = "POST",
#         headers = {{
#             ["Authorization"] = "Bearer {stripe_key}",
#             ["Content-Type"] = "application/x-www-form-urlencoded",
#         }},
#         body = "event_name=api_call&payload[stripe_customer_id]=" .. user_id .. "&payload[api_name]={api_name}&payload[count]=1",
#     }})
#     if err then
#         kong.log.err("Stripe error: ", err)
#     else
#         kong.log.debug("Stripe response: ", res.status)
#     end
# end
# """

# -----------------------------stripe function with helper call to get customer id--------------------------------
# def get_stripe_lua(api_name, stripe_key,helper_url):
#     return f"""
# local function send_to_stripe(premature, user_id)
#     if premature then return end
    
#     kong.log.err("### STRIPE CALLING - api: {api_name}, user_id: " .. user_id)
    
#     local http = require "resty.http"
#     local httpc = http.new()

# -- Step 1: Get Stripe customer ID from helper
#     local helper_res, helper_err = httpc:request_uri("{helper_url}:9000/stripe-customer/" .. user_id, {{
#         method = "GET",
#     }})

#     if helper_err then
#         kong.log.err("### HELPER ERROR: " .. helper_err)
#         return
#     end

#     if helper_res.status ~= 200 then
#         kong.log.err("### CUSTOMER NOT FOUND - user_id: " .. user_id)
#         return
#     end

#     local cjson = require "cjson"
#     local customer_data = cjson.decode(helper_res.body)
#     local stripe_customer_id = customer_data.stripe_customer_id
#     kong.log.err("### STRIPE CUSTOMER ID: " .. stripe_customer_id)

#     -- Step 2: Send usage to Stripe with stripe_customer_id

#     local res, err = httpc:request_uri("https://api.stripe.com/v1/billing/meter_events", {{
#         method = "POST",
#         headers = {{
#             ["Authorization"] = "Bearer {stripe_key}",
#             ["Content-Type"] = "application/x-www-form-urlencoded",
#         }},
#         body = "event_name=api_call&payload[stripe_customer_id]=" .. stripe_customer_id .. "&payload[api_name]={api_name}&payload[count]=1",
#     }})
#     if err then
#         kong.log.err("### STRIPE ERROR: " .. err)
#     else
#         kong.log.err("### STRIPE SUCCESS - status: " .. res.status .. " body: " .. res.body)
#     end
# end

# local user_id = ngx.req.get_headers()["user-id"]
# status = kong.response.get_status()

# if status >= 200 and status < 300 and user_id then

#     if "{api_name}" == "scfi_trend" then
#         kong.log.err("### RESPONSE RECEIVED - api: {api_name}, user_id: " .. user_id)
#         ngx.timer.at(0, send_to_stripe, user_id)
#         kong.log.err("### STRIPE TIMER STARTED - api: {api_name}")
#     end
# else
#     kong.log.err("### NO USER ID FOUND - api: {api_name}")
# end
# """

# -----------------------------------------------------------------------------------------

# -------------------------------------try without helper--------------------------------

def get_stripe_lua(api_name, stripe_key, gcp_project_id):
    return f"""
local function send_to_stripe(premature, user_id)
    if premature then return end

    kong.log.err("### STRIPE CALLING - api: {api_name}, user_id: " .. user_id)

    local http = require "resty.http"
    local cjson = require "cjson"

    ------------------------------------------------------------------
    -- LOCAL DEVELOPMENT VERSION
    -- Calls helper service to fetch stripe_customer_id
    ------------------------------------------------------------------
    --[[
    local httpc = http.new()

    local helper_res, helper_err = httpc:request_uri(
        "http://host.docker.internal:9000/stripe-customer/" .. user_id,
        {{
            method = "GET",
        }}
    )

    if helper_err then
        kong.log.err("### HELPER ERROR: " .. helper_err)
        return
    end

    if helper_res.status ~= 200 then
        kong.log.err("### CUSTOMER NOT FOUND - user_id: " .. user_id)
        return
    end

    local customer_data = cjson.decode(helper_res.body)
    local stripe_customer_id = customer_data.stripe_customer_id

    if not stripe_customer_id then
        kong.log.err("### NO STRIPE CUSTOMER ID RETURNED")
        return
    end

    kong.log.err("### STRIPE CUSTOMER ID: " .. stripe_customer_id)
    ]]
    ------------------------------------------------------------------
    -- GCP / GKE VERSION (COMMENTED FOR LOCAL TESTING)
    --
    -- Uncomment this section when running in GKE with
    -- Workload Identity enabled.
    ------------------------------------------------------------------

    
    local httpc = http.new()

    local token_res, token_err = httpc:request_uri(
        "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token",
        {{
            method = "GET",
            headers = {{
                ["Metadata-Flavor"] = "Google"
            }},
        }}
    )

    if token_err then
        kong.log.err("### TOKEN ERROR: " .. token_err)
        return
    end

    if token_res.status ~= 200 then
        kong.log.err("### TOKEN FETCH FAILED - status: " .. token_res.status)
        return
    end

    local token_data = cjson.decode(token_res.body)
    local access_token = token_data.access_token

    local firestore_url =
        "https://firestore.googleapis.com/v1/projects/{gcp_project_id}/databases/(default)/documents/customers-api/"
        .. user_id

    local httpc2 = http.new()

    local fs_res, fs_err = httpc2:request_uri(firestore_url, {{
        method = "GET",
        headers = {{
            ["Authorization"] = "Bearer " .. access_token,
        }},
    }})

    if fs_err then
        kong.log.err("### FIRESTORE ERROR: " .. fs_err)
        return
    end

    if fs_res.status ~= 200 then
        kong.log.err("### FIRESTORE NOT FOUND - user_id: "
            .. user_id .. " status: " .. fs_res.status)
        return
    end

    local doc = cjson.decode(fs_res.body)
    local fields = doc.fields or {{}}

    local stripe_customer_id =
        (fields.stripe_customer_id and fields.stripe_customer_id.stringValue) or
        (fields.stripeCustomerId and fields.stripeCustomerId.stringValue) or
        (fields.stripeId and fields.stripeId.stringValue)

    if not stripe_customer_id then
        kong.log.err("### NO STRIPE ID IN FIRESTORE DOC - user_id: " .. user_id)
        return
    end
    
    ------------------------------------------------------------------

    -- Send meter event to Stripe

    local httpc3 = http.new()

    local res, err = httpc3:request_uri(
        "https://api.stripe.com/v1/billing/meter_events",
        {{
            method = "POST",
            headers = {{
                ["Authorization"] = "Bearer {stripe_key}",
                ["Content-Type"] = "application/x-www-form-urlencoded",
            }},
            body = "event_name=api_call"
                .. "&payload[stripe_customer_id]=" .. stripe_customer_id
                .. "&payload[api_name]={api_name}"
                .. "&payload[count]=1",
        }}
    )

    if err then
        kong.log.err("### STRIPE ERROR: " .. err)
    else
        kong.log.err("### STRIPE SUCCESS - status: "
            .. res.status .. " body: " .. res.body)
    end
end

local user_id = ngx.req.get_headers()["user-id"]
local status = kong.response.get_status()

if status >= 200 and status < 300 and user_id then
    if "{api_name}" == "scfi_trend" then
        kong.log.err("### RESPONSE RECEIVED - api: {api_name}, user_id: " .. user_id)
        ngx.timer.at(0, send_to_stripe, user_id)
        kong.log.err("### STRIPE TIMER STARTED - api: {api_name}")
    end
else
    kong.log.err("### NO USER ID FOUND - api: {api_name}")
end
"""
 
# -----------------------------------------------------------------------------------------

# -------------------------------------try without helper--------------------------------
def initialize():
    for service in service_list:
        service_name = service["name"]
        service_paths = service['service_path']
        route_path = service['paths']
        api_name = route_path.replace("/", "_").strip("_")  # e.g. scfi_trend

        service_data = {
            "name": service_name,
            "url": f"{api_url}/api/v1{service_paths}/"
            # "url": f"http://host.docker.internal:{service['port']}/api/v1{service_paths}/"  # ← use service port
        }
        plugin_data = {"name": "jwt-firebase",
                "config.firebase_auth_stripe_role": "false",
                    "config.firebase_auth_plus_header": "false",
                    "config.no_auth_user_id": "false",
                    "config.project_id": project_id,
                }
        
        response = requests.post(f"{kong_admin_url}/services", data=service_data)
        if response.status_code == 201:
            print("Service:", response.text)
            route_data = {
                "paths[]": f"{route_path}",
                "name": f"{service_name}_route",
                "service.id": response.json()["id"],
                'hosts': host_url,
                'methods': ['GET', 'OPTIONS']
            }
            response2 = requests.post(f"{kong_admin_url}/routes", data = route_data)
            if response2.status_code == 201:
                print("route:", response2.text)
                if service['auth_plugin']:
                    if service['auth_plugin']['user_id']:
                        plugin_data["config.firebase_auth_plus_header"] = "true"
                    if service['auth_plugin']['stripe_role']:
                        plugin_data["config.firebase_auth_stripe_role"] = "true"
                    if service['auth_plugin']['no_auth']:
                        plugin_data["config.no_auth_user_id"] = "true"
                    response3 = requests.post(f"{kong_admin_url}/services/{service_name}/plugins", data=plugin_data)
                    if response3.status_code == 201:
                        print("plugin:", response3.text)
                    else:
                        print("Error1:", response3.status_code, response3.text)


            # Stripe post-function plugin---------------------------------------
                # stripe_lua = get_stripe_lua(api_name, stripe_secret_key,api_url)
                stripe_lua = get_stripe_lua(api_name, stripe_secret_key, project_id)
                stripe_plugin_data = {
                    "name": "post-function",
                    "config.header_filter[1]": stripe_lua
                }
                response4 = requests.post(f"{kong_admin_url}/services/{service_name}/plugins", data=stripe_plugin_data)
                if response4.status_code == 201:
                    print("Stripe Plugin:", service_name)
                else:
                    print("Error Stripe plugin:", response4.status_code, response4.text)
            else:
                print("Error2:", response2.status_code, response2.text)
            #--------------------------------------------------------------------------  
        else:
            print("Error3:", service["name"], response.status_code, response.text)
        
    print("task completed")

def cleanup():
    for service in service_list:
        service_name = service["name"]
        response = requests.delete(f"{kong_admin_url}/routes/{service_name}_route")
        if response.status_code != 204:
            print("error", service["name"], response.status_code, response.text)
            continue

        response = requests.delete(f"{kong_admin_url}/services/{service_name}")
        if response.status_code != 204:
            print("error", service["name"], response.status_code, response.text)

    print("Cleanup completed")


# cleanup()
initialize()