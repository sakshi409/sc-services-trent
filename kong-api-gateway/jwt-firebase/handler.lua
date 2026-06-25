local constants = require "kong.constants"
local local_constants = require "kong.plugins.jwt-firebase.constants"
local jwt_decoder = require "kong.plugins.jwt.jwt_parser"
local jwt_resty = require "resty.jwt"
local json = require "cjson"

local shm = "/dev/shm/kong.jwt-firebase.pubkey"
local fmt = string.format
local kong = kong
local type = type
local ipairs = ipairs
local tostring = tostring
local re_gmatch = ngx.re.gmatch
local re_match = ngx.re.match
local ngx_set_header = ngx.req.set_header
local rep = string.rep
local find = string.find
local sub = string.sub
local decode_base64 = ngx.decode_base64
local tostring = tostring
local pcall = pcall
local assert = assert

local JwtHandler = {}

JwtHandler.PRIORITY = 70
JwtHandler.VERSION = "1.0.0"

local function retrieve_token(conf)
  local args = kong.request.get_query()
  for _, v in ipairs(conf.uri_param_names) do
    if args[v] then
      return args[v]
    end
  end

  local var = ngx.var
  for _, v in ipairs(conf.cookie_names) do
    local cookie = var["cookie_" .. v]
    if cookie and cookie ~= "" then
      return cookie
    end
  end

  local authorization_header = kong.request.get_header("authorization")
  if authorization_header then
    local m, err = re_match(authorization_header, "\\s*[Bb]earer\\s+(.+)")
    if not m then
      return authorization_header
    end
    local iterator, iter_err = re_gmatch(authorization_header, "\\s*[Bb]earer\\s+(.+)")
    if not iterator then
      return nil, iter_err
    end

    local m, err = iterator()
    if err then
      return nil, err
    end

    if m and #m > 0 then
      return m[1]
    end
  end
end

local function grab_pemkey_key_bykid(conf, kid)
  local http = require "resty.http"
  local httpc = http.new()
  local cmd, err = httpc:request_uri(conf.pemKey, {
    method = "GET",
  })
  
  if not cmd then
    kong.log.err("Failed to make request: ", err)
    return
  end

  if cmd.status == 200 then
    local pemkey = json.decode(cmd.body)[kid]
    return pemkey
  else
    kong.log.err("Request failed with status code: ", cmd.status)
    return nil
  end
end

local function verify_custom_token(firebase_api_key, token)
  local http = require "resty.http"
  local httpc = http.new()
  local firebase_api_url = 'https://www.googleapis.com/identitytoolkit/v3/relyingparty/verifyCustomToken?'
  local full_url = firebase_api_url .. 'key=' .. firebase_api_key
  local cmd, err = httpc:request_uri(full_url, {
    method = "POST",
    headers = {
      ["Content-Type"] = "application/json",
  },
  body = json.encode({ token = token, returnSecureToken = true }),
  })
  
  if not cmd then
    kong.log.err("Failed to make request: ", err)
    return
  end

  if cmd.status == 200 then
    -- local pemkey = json.decode(cmd.body)[kid]
    return true
  else
    kong.log.err("Request failed with status code: ", cmd.status)
    return false
  end
end

local function grab_public_key_bykid(t_kid, conf)
  local http = require "resty.http"
  local httpc = http.new()
  kong.log.debug("### grab_public_key_bykid() " .. t_kid)
  local cmd, err = httpc:request_uri(conf.jwks_uri, {
    method = "GET",
  })
  
  if not cmd then
    kong.log.err("Failed to make request: ", err)
    return
  end
  
  if cmd.status == 200 then
    local public_key = cmd.body
    kong.log.debug("### Public Key: " .. public_key)
    return public_key
  else
    kong.log.err("Request failed with status code: ", cmd.status)
    return nil
  end
end

local function push_public_key_into_file(publickey, dir)
  kong.log.debug("### push_public_key_into_file() - " .. publickey .. " - "  .. dir)
  local cmd = "echo -n \"" .. publickey .. "\" > " .. shm
  kong.log.debug("### cmd: " ..  cmd)

  local cmd_handle, err = io.popen(cmd)
  if not cmd_handle then
    cmd_handlel:close()
    return false
  end
  cmd_handle:close()
  return true
end

local function get_public_key_from_file(dir)
  kong.log.debug("### get_public_key_from_file(): " .. dir)
  local file, err = io.open(dir, "r")
  if not file then
    return nil
  end
  io.input(file)
  content = io.read("*a")
  io.close(file)
  return content
end


local function do_authentication(conf)
  if conf.no_auth_user_id then
    ngx.req.set_header("user-id", "temp")
    return true
  end

  if conf.firebase_auth_plus_header then
    local token, err = retrieve_token(conf)
    if err then
      kong.log.err(err)
      return kong.response.exit(500, { message = "An unexpected error occurred" })
    end
    
    local token_type = type(token)
    if token_type ~= "string" then
      if token_type == "nil" then
        return false, { status = 401, message = "Unauthorized" }
      elseif token_type == "table" then
        return false, { status = 401, message = "Multiple tokens provided" }
      else
        return false, { status = 401, message = "Unrecognizable token" }
      end
    end

    local jwt, err = jwt_decoder:new(token)
    if err then
      return false, { status = 401, message = "Bad token; " .. tostring(err) }
    end

    local claims = jwt.claims
    local header = jwt.header

    local hd_alg = jwt.header.alg
    kong.log.debug("### header.alg: " .. hd_alg)
    
    if not hd_alg or hd_alg ~= conf.alg then
      return false, { status = 401, message = "Invalid algorithm" }
    end

    -- -- Verify the "exp" 
    kong.log.debug("### Checking exp ... ")
    local ok_claims, errors = jwt:verify_registered_claims(conf.claims_to_verify)
    if not ok_claims then
      return false, { status = 401, errors = errors }
    end
    -- -- Verify the "exp" with "maximum_expiration" value
    kong.log.debug("### Checking additional maximum expiration ...")
    if conf.maximum_expiration ~= nil and conf.maximum_expiration > 0 then
      local ok, errors = jwt:check_maximum_expiration(conf.maximum_expiration)
      if not ok then
        return false, { status = 401, errors = errors }
      end
    end

     -- -- Verify the "sub" must be non-empty
     local pl_sub  = jwt.claims.sub
     kong.log.debug("### payload.sub: " .. pl_sub)
     if not pl_sub then
       return false, { status = 401, message = "the sub must be non-empty in the header" }
     end

    local conf_admin = conf.admin

    if conf_admin then
      
      local firebase_api_key = conf.firebase_api_key
      local valid = verify_custom_token(firebase_api_key, token)

      if not valid then
        ngx.status = 401
        ngx.header["Content-Type"] = "application/json"
        ngx.say('{"Reason":"invalid twt token"}')
        ngx.exit(ngx.HTTP_OK)
      end
    end
  
    if not conf_admin then 
      -- -- Verify issuer 
      local pl_iss = jwt.claims.iss
      kong.log.debug("### payload.iss : " .. pl_iss)
      local conf_iss = conf.iss_path .. conf.project_id
      kong.log.debug("### conf_iss: " .. conf_iss)
      if not pl_iss or pl_iss ~= conf_iss then
        return false, { status = 401, message = "Invalid iss in the header" }
      end
      -- -- Verify the "aud"
      local pl_aud = jwt.claims.aud
      kong.log.debug("### payload.aud: " .. pl_aud)
      kong.log.debug("### conf.project_id: " .. conf.project_id)
      if not pl_aud or pl_aud ~= conf.project_id then
        return false, { status = 401, message = "Invalid aud in the header"}
      end

      local kid = jwt.header.kid
      -- https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com
      -- local pemKey = "-----BEGIN CERTIFICATE-----\nMIIDHDCCAgSgAwIBAgIIM01IOdTi3cMwDQYJKoZIhvcNAQEFBQAwMTEvMC0GA1UE\nAwwmc2VjdXJldG9rZW4uc3lzdGVtLmdzZXJ2aWNlYWNjb3VudC5jb20wHhcNMjMw\nOTAzMDczMTUwWhcNMjMwOTE5MTk0NjUwWjAxMS8wLQYDVQQDDCZzZWN1cmV0b2tl\nbi5zeXN0ZW0uZ3NlcnZpY2VhY2NvdW50LmNvbTCCASIwDQYJKoZIhvcNAQEBBQAD\nggEPADCCAQoCggEBAKdjIcvAwx2jhxJjMr3CsaB7qsE6yhWUDtTOxW7h7pnpxIMI\n0pvlW5rIZsdE7rSzZTEmbxYjivvFYRcU59vVtIrB/yHzD8M6DPdbEaABTTq8FMqA\nGbtDWE9FjRlrnA0cEWQFEn7c2eyhcS8z2hA02IwBH9jei3sKLW1aKrJT2rqztaut\nvIJIU7G4Yp2i7h1EeZUyyJ2dsvbJlGWJ1cf46EKzD9txB0udpoXnPC3uqYwnUj24\n3uXOBAQoE89UL0c4lDLx6hE4yYSsLOUUKktiv2OjyUake0CyuLt7c27bPHQImv0P\n0PVDXvmSeS2LkzEIZNRb0gR6HPM12y5O53avaU0CAwEAAaM4MDYwDAYDVR0TAQH/\nBAIwADAOBgNVHQ8BAf8EBAMCB4AwFgYDVR0lAQH/BAwwCgYIKwYBBQUHAwIwDQYJ\nKoZIhvcNAQEFBQADggEBAAStnu5NH0Gi+vvWaitdCqHUVeOqXMPAMorptAAhEnW1\n/v9PjSAqe/kasW0cyfHNvoiqxKSdlOQcTWGewBv3UMWYyR2v0Q6HckQsSBTM1iWC\nPSceS2XIG8Vs7I4bMsr2E4THCtEXY1vf5k0LakKpm0EwxQmSc1o1M/KuOuAsfVSc\nGOgno+5ORQ5NRS126oRDOFGNMe9tuAxMz89l5TuE+7vhrR3qqH37I/+dzicF/0/B\nCnPSzRI5siKhm5it1fp5+WhoC90QhTzSedWE6WNG1feRsfgNF8z9ldgK+/niQ1MW\n+TluNoH+Czx4PsvBq7J/eQR7WpnddExatvBPtAGUNhM=\n-----END CERTIFICATE-----\n"
      local pemkey = grab_pemkey_key_bykid(conf, kid)
      local jwt_verify, err = jwt_resty:verify(pemkey, token)
      if not jwt_verify.verified then
        ngx.status = 422
        ngx.header["Content-Type"] = "application/json"
        ngx.say('{"Reason":"invalid twt token"}')
        ngx.exit(ngx.HTTP_OK)
      end
  
      
      if conf.firebase_auth_stripe_role then
        local conf_min_stripe = conf.min_stripe_role
        local pl_stripe_role = jwt.claims.stripeRole
        if not pl_stripe_role or conf_min_stripe > tonumber(pl_stripe_role) then 
          ngx.status = 401
          ngx.header["Content-Type"] = "application/json"
          ngx.say('{"Reason":"Invalid role"}')
          ngx.exit(ngx.HTTP_OK)
        end
      end
    end
    
    -- Pud user-id into request header
    if conf.uid_inreq_header then
      ngx_set_header(local_constants.HEADERS.TOKEN_USER_ID, pl_sub)
      kong.log.debug("### Set " .. local_constants.HEADERS.TOKEN_USER_ID .. ": " .. pl_sub .. "in the request header")
    end
    local pl_user_id = jwt.claims.user_id
    if pl_user_id then
      ngx.req.set_header("user-id", pl_user_id)
    end



  end
  return true
end



function JwtHandler:access(conf)
  if ngx.var.request_method ~= "OPTIONS" then 
    local ok, err = do_authentication(conf)
    if not ok then
      return kong.response.exit(err.status, err.errors or { message = err.message })
    end
  else
    return true
  end
end

return JwtHandler