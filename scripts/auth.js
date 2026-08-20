db = connect('mongodb://localhost/conf');

pipeline = [
    {'$match': {}},
    {'$project': {'_id': 0}},
    {'$group': {'_id': 0, 'merged':{'$mergeObjects': '$$ROOT'}}},
    {'$replaceRoot': {'newRoot': "$merged"}},
    {'$merge': {'into': 'conf'}}
];

db.conf.aggregate(pipeline=pipeline);

// delete the files that dont have both a and b
pipeline = {"$nor": [{'$and': [{'auth': {'$exists': true}}, {'env_name': {'$exists': true}}]}]};

db.conf.deleteMany(pipeline);