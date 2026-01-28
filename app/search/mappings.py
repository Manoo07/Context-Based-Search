"""
Elasticsearch index mappings and schemas.
"""

# Movie index mapping
MOVIE_INDEX_MAPPING = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
        "analysis": {
            "analyzer": {
                "movie_analyzer": {
                    "type": "standard",
                    "stopwords": "_english_"
                }
            }
        }
    },
    "mappings": {
        "properties": {
            "movie_id": {
                "type": "integer"
            },
            "title": {
                "type": "text",
                "analyzer": "movie_analyzer",
                "fields": {
                    "keyword": {
                        "type": "keyword",
                        "ignore_above": 256
                    },
                    "raw": {
                        "type": "text",
                        "analyzer": "standard"
                    }
                }
            },
            "genres": {
                "type": "keyword"
            },
            "release_year": {
                "type": "integer"
            },
            "release_date": {
                "type": "date",
                "format": "yyyy-MM-dd||yyyy||epoch_millis"
            },
            "imdb_url": {
                "type": "keyword",
                "index": False
            },
            "popularity": {
                "type": "float"
            },
            "rating_count": {
                "type": "integer"
            },
            "average_rating": {
                "type": "float"
            }
        }
    }
}
