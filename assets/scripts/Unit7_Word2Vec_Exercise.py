# Unit 7 - Word2Vec Lectureacts exercise using the OpinRank hotel reviews dataset

# Import packages
import gzip    # Reads compressed .gz dataset
import gensim  # Word2Vec and text preprocessing


# 1. Read and preprocess the data. 
# Reads each review from the file and turns it into a list of tokens. 
# Lowercase, punctuation and numbers removed.
def read_input(input_file):
    with gzip.open(input_file, 'rb') as f:
        for i, line in enumerate(f):
            if i % 10000 == 0:
                print(f"read {i} reviews")  # progress update
            yield gensim.utils.simple_preprocess(line)

documents = list(read_input("reviews_data.txt.gz"))
print(f"Total reviews: {len(documents)}")

# 2. Build the vocabulary and train the model. 
# Word2Vec builds a vocabulary of every word, giving each one a random vector, 
# Trains the vectors so that words used in similar contexts end up with similar vectors.

model = gensim.models.Word2Vec(
        documents,
        vector_size=150,   # each word is represented by 150 numbers
        window=10,         # looks at up to 10 words for context
        min_count=2,       # ignores words that appear fewer than 2 times
        workers=10,        # number of CPU threads used for training
        epochs=10)         # number of passes over the whole dataset

# 3 Save the trained model
model.save("word2vec_opinrank.model")

# 4. Check what the model learned

# Words most similar to "dirty"
word = "dirty"
print(model.wv.most_similar(positive=word))

# Words most similar to "polite"
word = ["polite"]
print(model.wv.most_similar(positive=word, topn=6))

# Compare pairs of words using cosine similarity
print("dirty vs smelly:", model.wv.similarity(w1="dirty", w2="smelly"))  
print("dirty vs clean: ", model.wv.similarity(w1="dirty", w2="clean"))   
