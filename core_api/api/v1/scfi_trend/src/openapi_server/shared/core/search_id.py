import sqlalchemy, logging, os
from sqlalchemy.orm import Session
from openapi_server.shared.models.infare_request import SearchRequest
from datetime import datetime
from openapi_server.shared.core.airline_list_function import fetch_airline_list
from urllib.parse import urlparse
from openapi_server.shared.config import column_app_dict

logger = logging.getLogger(__name__)

def get_app_name(request):
	url = request.headers.get('origin')
	logger.info(f"url {url}")
	if url == None:
		url = "https://developer.farex.ai"
	parsed_url = urlparse(url)
	host_name = parsed_url.netloc

	# host_name = "customer-sc-qa.firebaseapp"
	project_id = os.getenv("PROJECT")
	# project_id = "seatcash-qa"
	logger.info(f"project id: {project_id}, host name : {host_name}")
	for key, value in column_app_dict[project_id].items():
		if key == host_name:
			return value
	else:
		return "developer"

def get_search_id(origin, destination, departure_date, model_version, return_date, search_class, agg_level, airline, include_summary, min_stops, max_stops, locale, db: Session, params, user_id, app_name):
	is_one_way=0
	if return_date == None:
		is_one_way = 1
	if airline == None:
		airline = fetch_airline_list(db, origin, destination, search_class,is_one_way,model_version)
	if model_version == None:
		model_version = -1
	try:
		# logger.info(f"Before adding search request to db {datetime.now()}")
		request_to_add=SearchRequest(agg_level=agg_level,origin=origin,destination=destination,departure_date=departure_date,search_class=sorted(search_class),
			carrier=sorted(airline),min_stops=-1 if min_stops==None else min_stops,max_stops=-1 if max_stops==None else max_stops,user_id=user_id,created_at=datetime.now(),status="active",is_one_way=is_one_way,
			return_date=return_date if return_date else departure_date,page=params.page,size=params.size,locale=locale,model_version=model_version, app=app_name, include_summary=include_summary)
		db.add(request_to_add)
		db.commit()
		search_id = request_to_add.id
	except sqlalchemy.exc.IntegrityError as e:
		db.rollback()
		# fetch search_id as it is already exists in database 
		# logger.info(f"Search request already exists, fetching search id {datetime.now()}")
		columns_request = [
		SearchRequest.search_class.label("search_class"),
		sqlalchemy.sql.expression.bindparam("agg_level", agg_level),
		SearchRequest.id.label("id"),

		]
		if agg_level == "airline":
			columns_request.append(
				SearchRequest.carrier.label("airline")	
			)
		else:
			columns_request.append(
				sqlalchemy.sql.expression.bindparam("airline", None), 
			)
		query_request = db.query( *columns_request).filter( 
			SearchRequest.origin == origin,  
			SearchRequest.destination == destination,
			SearchRequest.departure_date == departure_date,
			SearchRequest.user_id == user_id,
			SearchRequest.status == 'active',
			SearchRequest.page == params.page,
			SearchRequest.size == params.size,
			SearchRequest.locale == locale,
			SearchRequest.agg_level == agg_level,
			SearchRequest.model_version == model_version,
			SearchRequest.app == app_name,
			# SearchRequest.include_summary == include_summary
		)
		is_one_way=0
		if return_date == None:
			return_date = departure_date
			is_one_way = 1

		query_request = query_request.filter(
			SearchRequest.is_one_way == is_one_way,
			SearchRequest.return_date == return_date	
			)
		
		query_request=query_request.group_by(SearchRequest.id)		
			
		if min_stops != None:
			query_request = query_request.filter(SearchRequest.min_stops == min_stops)
		else:
			query_request = query_request.filter(SearchRequest.min_stops == -1)
		if max_stops != None:
			query_request = query_request.filter(SearchRequest.max_stops == max_stops)
		else:
			query_request = query_request.filter(SearchRequest.max_stops == -1)
		
		query_request = query_request.filter(SearchRequest.search_class == sorted(search_class))
		query_request = query_request.group_by(SearchRequest.search_class)

		if airline:
			query_request = query_request.filter(SearchRequest.carrier == sorted(airline))
		
		if agg_level == "airline":
			query_request = query_request.group_by(SearchRequest.carrier)

		search_request = query_request.first()
		search_id=search_request.id
	# logger.info(f"Search id is {search_id} {datetime.now()}")
	return search_id
