# configure public db for testing and development.

mongosh --eval "rs.initiate({_id: 'rs0', members: [{_id: 0, host: 'public:27017'}]})"

mongosh --eval "db.adminCommand({setFeatureCompatibilityVersion: '7.0', confirm: true, writeConcern: { wtimeout: 100 }})"

RECCOUNT=$(mongosh 'mongodb://localhost:27017/public' --quiet --eval="db.records.countDocuments()") ;

if [[ $RECCOUNT -eq 0 ]]
then
  mongoimport --jsonArray --db public --collection records --file /data/test-data/public.records.json ;
  mongoimport --jsonArray --db public --collection records --file /data/test-data/public_records.json ;
  mongosh 'mongodb://localhost:27017/public' --quiet --eval="db.records.createIndex({persistent_id:1})" ;
else
  echo "public records already populated"
fi