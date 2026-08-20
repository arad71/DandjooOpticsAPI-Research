# configure curation db for testing and development.

mongosh --eval "rs.initiate({_id: 'rs1', members: [{_id: 0, host: 'curation:27017'}]})"

mongosh --eval "db.adminCommand({setFeatureCompatibilityVersion: '7.0', confirm: true, writeConcern: { wtimeout: 100 }})"

SUBCOUNT=$(mongosh 'mongodb://localhost:27017/curation' --quiet --eval="db.submissions.countDocuments()") ;

RECCOUNT=$(mongosh 'mongodb://localhost:27017/curation' --quiet --eval="db.records.countDocuments()") ;

TAXCOUNT=$(mongosh 'mongodb://localhost:27017/curation' --quiet --eval="db.taxonomy.countDocuments()") ;

if [[ $SUBCOUNT -eq 0 ]]
then
  mongoimport --jsonArray --db curation --collection submissions --file /data/test-data/curation.submissions.json ;
  mongoimport --jsonArray --db curation --collection submissions --file /data/test-data/curation_submissions.json ;
  mongosh 'mongodb://localhost:27017/curation' --quiet --eval="db.submissions.createIndex({persistent_id:1})" ;
else
  echo "curation submissions already populated"
fi

if [[ $RECCOUNT -eq 0 ]]
then
  mongoimport --jsonArray --db curation --collection records --file /data/test-data/curation.records.json ;
  mongoimport --jsonArray --db curation --collection records --file /data/test-data/curation_records.json ;
  mongosh 'mongodb://localhost:27017/curation' --quiet --eval="db.records.createIndex({persistent_id:1})" ;
else
  echo "curation records already populated"
fi

if [[ $TAXCOUNT -eq 0 ]]
then
  # mongoimport --jsonArray --db curation --collection taxonomy --file /data/test-data/curation.taxonomy.json ;
  mongoimport --jsonArray --db curation --collection taxonomy --file /data/test-data/curation_taxonomy.json ;
  mongosh 'mongodb://localhost:27017/curation' --quiet --eval="db.taxonomy.createIndex({scientific_name:1})" ;
else
  echo "curation taxonomy already populated"
fi