# configure conf db for testing and development.

mongosh --eval "rs.initiate({_id: 'rs2', members: [{_id: 0, host: 'conf:27017'}]})"

mongosh --eval "db.adminCommand({setFeatureCompatibilityVersion: '7.0', confirm: true, writeConcern: { wtimeout: 100 }})"

RECCOUNT=$(mongosh 'mongodb://localhost:27017/conf' --quiet --eval="db.conf.countDocuments()") ;

GEOCOUNT=$(mongosh 'mongodb://localhost:27017/conf' --quiet --eval="db.geospatial.countDocuments()") ;

if [[ $RECCOUNT -eq 0 ]]
then
  mongoimport --jsonArray --db conf --collection conf --file ./data/test-data/conf.conf.json ;
  mongoimport --jsonArray --db conf --collection conf --file ./data/test-data/auth.json ;
  mongosh -f /scripts/auth.js
else
  echo "conf already populated"
fi

if [[ $GEOCOUNT -eq 0 ]]
then
  mongoimport --jsonArray --db conf --collection geospatial --file /data/test-data/conf.geospatial.json ;
else
  echo "geospatial already populated"
fi