## Setup

Before running the project, you need to add auth.json to directory /tests/test-data  
auth.json has the format:  
[{
    "auth":{
        "client_id": string,
        "client_secret": string,
        "domain": string,
        "audience": string,
        "urn": string
    }
}]
  
### Run containers and pytest 
- cd into project root
- docker compose up -d
- run pytests: docker exec optics-api pytest
- open docs in browser: http://localhost:8000/docs  
- stop and remove containers/volumes/network: docker compose down -v
  
Note that Compose.yml will instantiate several mongo db containers locally for testing and development purposes (listed below). Shell scripts: conf_conf.sh, curation_conf.sh and public_conf.sh are used to configure and populate these collections during compose.
  
| Container Name | DB Name | Collection Name | Description |
| --- | --- | --- | --- |
| curation | curation | records | Dandjoo curation records (for local dev).|
| curation | curation | submissions | Dandjoo curation submissions (for local dev).|
| curation | curation | taxonomy | Dandjoo taxonomy collection (for local dev).|
| curation | deleted | records | Contains deleted Dandjoo curation records (for local dev).|
| curation | deleted | submissions | Contains deleted Dandjoo curation submissions (for local dev).|
| public | public | records | Dandjoo |
| conf | conf | conf | contains configuration environment variables.|
| conf | conf | geospatial | contains geospatial boundaries used for validation.|
  
  
### Environment variables  
- When deploying provide the following environment variables:
- CONF_URI, CONF_DB, CONF_COLLECTION (specifies the location of the conf collection).
- To see an example of the conf data please see: tests > test-data > conf.conf.json
  
  
### Other Notes
- The Dandjoo Optics api relies on the mongo transaction API, hence the mongo servers specified in CURATION_HOST/PUBLIC_HOST must be replica sets or sharded cluster.