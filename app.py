import os
from dotenv import load_dotenv
from pymongo import MongoClient
from flask import Flask, request
# CORRECTED: All necessary imports are clean and in one place
from ariadne import QueryType, MutationType, make_executable_schema, gql, ObjectType
# CORRECT
from ariadne.contrib.flask import GraphQL

# Load environment variables from .env file
load_dotenv()

# Get the connection string from the environment variable
MONGO_URI = os.getenv("MONGO_URI")

# Connect to MongoDB
client = MongoClient(MONGO_URI)
db = client.starwar # Select the 'starwar' database

# Get references to your collections
characters_collection = db.characters
species_collection = db.species

print("✅ Connected to MongoDB!")

# --- Define Resolvers ---
query = QueryType()
mutation = MutationType()

# ObjectType now matches your lowercase 'characters' and 'species' types
character = ObjectType("characters")
species = ObjectType("species")

@character.field("id")
def resolve_character_id(obj, *_):
    return obj["_id"]

@species.field("id")
def resolve_species_id(obj, *_):
    return obj["_id"]

# --- Query Resolvers ---
@query.field("getCharacterByName")
def resolve_getCharacterByName(_, info, name):
    found_character = characters_collection.find_one({"name": name})
    return found_character

@query.field("getCharactersByHomeworld")
def resolve_getCharactersByHomeworld(_, info, homeworld):
    characters = characters_collection.find({"homeworld": homeworld})
    return list(characters)

@query.field("getAllSpecies")
def resolve_getAllSpecies(_, info):
    all_species = species_collection.find({})
    return list(all_species)

# --- Mutation Resolvers ---
@mutation.field("createCharacter")
def resolve_createCharacter(_, info, input):
    new_character_data = input
    result = characters_collection.insert_one(new_character_data)
    created_character = characters_collection.find_one({"_id": result.inserted_id})
    return created_character

@mutation.field("updateCharacter")
def resolve_updateCharacter(_, info, name, updates):
    characters_collection.update_one({"name": name}, {"$set": updates})
    updated_character = characters_collection.find_one({"name": name})
    return updated_character

@mutation.field("deleteCharacter")
def resolve_deleteCharacter(_, info, name):
    result = characters_collection.delete_one({"name": name})
    if result.deleted_count == 1:
        return f"Successfully deleted character: {name}"
    else:
        return f"Could not find character: {name}"

# --- Schema Definition ---
type_defs = gql("""
  type characters {
    id: ID!
    name: String
    height: String
    mass: String
    hair_colors: [String]
    skin_colors: [String]
    eye_colors: [String]
    birth_year: String
    gender: String
    homeworld: String
    species: String
  }

  type species {
    id: ID!
    name: String
    classification: String
    designation: String
    average_height: String
    hair_colors: [String]
    skin_colors: [String]
    eye_colors: [String]
    average_lifespan: String
    language: String
    homeworld: String
  }

  input CharacterInput {
    name: String!
    height: String
    mass: String
    gender: String
    homeworld: String
  }
  
  input CharacterUpdateInput {
    height: String
    mass: String
    homeworld: String
  }

  type Query {
    getCharacterByName(name: String!): characters
    getCharactersByHomeworld(homeworld: String!): [characters]
    getAllSpecies: [species]
  }

  type Mutation {
    createCharacter(input: CharacterInput!): characters
    updateCharacter(name: String!, updates: CharacterUpdateInput!): characters
    deleteCharacter(name: String!): String
  }
""")

# Create the executable schema
schema = make_executable_schema(type_defs, query, mutation, character, species)

# --- Start the Flask Web Server ---
app = Flask(__name__)

# CORRECTED: This is the single, modern way to set up the GraphQL endpoint
graphql_app = GraphQL(schema, debug=True)

@app.route("/graphql", methods=["GET", "POST"])
def graphql_server():
    return graphql_app.handle(request)

if __name__ == "__main__":
    app.run(debug=True)