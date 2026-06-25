local typedefs = require "kong.db.schema.typedefs"


return {
  name = "jwt-firebase",
  fields = {
    -- { run_on = typedefs.run_on_first },
    { consumer = typedefs.no_consumer },
    { protocols = typedefs.protocols_http },
    { config = {
        type = "record",
        fields = {
          { uri_param_names = {
              type = "set",
              elements = { type = "string" },
              default = { "jwks" },
              }, 
          },
          { cookie_names = {
              type = "set",
              elements = { type = "string" },
              default = {}
            }, 
          },
	        { uid_inreq_header = { type = "boolean", default = true }, },
          { claims_to_verify = {
              type = "set",
	            default = { "exp" },
              elements = {
                type = "string",
                one_of = { "exp", "nbf" },
                }, 
              }, 
            },
          { maximum_expiration = {
            type = "number",
            default = 0,
            between = { 0, 31536000 },
            }, 
          },
          {jwks_uri = { type = "string", default = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"}, },
	        {project_id = { type = "string", default = "seatcash-qa" }, },
          {alg = { type = "string", default = "RS256" }, },
          {iss_path = { type = "string", default = "https://securetoken.google.com/" }, },
          {firebase_auth_plus_header = { type = "boolean", default = true }, },
          {firebase_auth_stripe_role = { type = "boolean", default = true }, },
          {no_auth_user_id = { type = "boolean", default = false }, },
          {min_stripe_role = { type = "number", default =1}, },
          {pemKey = { type = "string", default = "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"}, },
          {admin = {type = "boolean", default = false}},
          {firebase_api_key = { type = "string", default = "AIzaSyBWw_-v6BIGIbjtlnIS2s2RyNbaX_UONtE" }, },
        },
      },
    },
  },
}