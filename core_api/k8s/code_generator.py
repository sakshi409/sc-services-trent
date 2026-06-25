import subprocess
import argparse
import os


apis = {
	"devportal_kong": {"route": "/devportal_kong", "min_replicas": 1, "max_replicas": 3},
	"scfi_price_v1": {"route": "/api/v1/scfi/price", "min_replicas": 3, "max_replicas": 3},
	"scfi_score_v1": {"route": "/api/v1/scfi/score", "min_replicas": 1, "max_replicas": 3},
	"scfi_summary_v1": {"route": "/api/v1/scfi/summary", "min_replicas": 1, "max_replicas": 3},
	"scfi_trend_v1": {"route": "/api/v1/scfi/trend", "min_replicas": 3, "max_replicas": 3},
	"scfi_filter_v1": {"route": "/api/v1/scfi/filter", "min_replicas": 1, "max_replicas": 3},
	"scfi_allproducts_v1": {"route": "/api/v1/scfi/all_products", "min_replicas": 1, "max_replicas": 3},
	"scfi_track_v1": {"route": "/api/v1/scfi/track", "min_replicas": 1, "max_replicas": 3},
	"scfi_date_v1": {"route": "/api/v1/scfi/date", "min_replicas": 1, "max_replicas": 3},
	"scfi_populardestinations_v1": {"route": "/api/v1/scfi/popular_destinations", "min_replicas": 1, "max_replicas": 3},
	"scpx_offers_v1": {"route": "/api/v1/scpx/offers", "min_replicas": 1, "max_replicas": 3},
	"scpx_flights_v1": {"route": "/api/v1/scpx/flights", "min_replicas": 1, "max_replicas": 3},
	"scpx_orders_v1": {"route": "/api/v1/scpx/orders", "min_replicas": 1, "max_replicas": 3},
	"scpx_refunds_v1": {"route": "/api/v1/scpx/refunds", "min_replicas": 1, "max_replicas": 3},
	"scfi_meeting_v1": {"route": "/api/v1/scfi/meeting", "min_replicas": 1, "max_replicas": 3},
}


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument('build')
	parser.add_argument('filename')
	parser.add_argument('workdir')

	args = parser.parse_args()

	build = args.build
	k8s_file_name=args.filename
	workdir = args.workdir

	project = os.getenv("PROJECT", None)
	sql_host = os.getenv("SQL_HOST", None)

	# env_file_name="environment.ts"
	# if env == "staging":
	# 	env_file_name = "environment.staging.ts"
	# elif env == "prod":
	# 	env_file_name = "environment.prod.ts"

	# path=os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..','src/environments/{}'.format(env_file_name)))
	# cmd="grep version= {} | sed 's/.*=//g;s/\"//g' ".format(path)
	
	# version=subprocess.getoutput(cmd).strip()
	# print(version)
	# with open("{}/version.txt".format(workdir), "w") as f:
	# 	f.write(version)

	with open(os.path.join(os.path.dirname(os.path.realpath(__file__)),'{}'.format(k8s_file_name)),'r') as inf:
		read_data= inf.read()
		for api_name, api_info in apis.items():
			cpu = "80m"
			if api_name in ["scfi_price_v1", "scfi_trend_v1"] and project == "seatcash-prod":
				cpu = "512m"
			api_route = api_info["route"]
			min_replicas = str(api_info["min_replicas"])
			max_replicas = str(api_info["max_replicas"])
			with open("{}/{}".format(workdir,f'{api_name}.yaml'),'w') as opf:
				opf.write(read_data
				.replace('%BUILD%', build) 
				.replace('%PROJECT%', project) 
				.replace('%SQL_HOST%', sql_host) 
				.replace('%API_NAME%', api_name.replace("_","-")) 
				.replace('%IMAGE_NAME%', api_name) 
				.replace('%API_MATCH_ROUTE%', api_route)
				.replace('%MIN_REPLICAS%', min_replicas)
				.replace('%MAX_REPLICAS%', max_replicas)
				.replace('%CPU%', cpu)
				)

if __name__ == "__main__":
	main()