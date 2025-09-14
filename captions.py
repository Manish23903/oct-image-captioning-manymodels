import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Dense, Dropout, Embedding, LSTM, add
import pickle

# === Load Vocabulary, Features, and Descriptions ===
wordtoix = pickle.load(open(r'C:\Users\MANJUSREE\OneDrive\Desktop\oct image detection\words0_smart0.pkl', "rb"))
ixtoword = pickle.load(open(r'C:\Users\MANJUSREE\OneDrive\Desktop\oct image detection\words2_smart2.pkl', "rb"))
features = pickle.load(open(r'C:\Users\MANJUSREE\OneDrive\Desktop\oct image detection\images1.pkl', "rb"))

with open(r'C:\Users\MANJUSREE\OneDrive\Desktop\oct image detection\data_smart_0.pkl', 'rb') as f:
    data2 = pickle.load(f)



vocab_size = len(wordtoix) + 1

# === Get max caption length ===
def to_lines(descriptions):
    all_desc = []
    for key in descriptions:
        all_desc.extend(descriptions[key])
    return all_desc

def get_max_length(descriptions):
    lines = to_lines(descriptions)
    return max(len(d.split()) for d in lines)

max_length = get_max_length(data2)

# === Load GloVe embeddings ===
embedding_dim = 200
embeddings_index = {}
with open(r"C:\Users\MANJUSREE\OneDrive\Desktop\oct image detection\glove.6B.200d.txt", encoding="utf-8") as f:
    for line in f:
        values = line.split()
        word = values[0]
        coefs = np.asarray(values[1:], dtype='float32')
        embeddings_index[word] = coefs

embedding_matrix = np.zeros((vocab_size, embedding_dim))
for word, i in wordtoix.items():
    embedding_vector = embeddings_index.get(word)
    if embedding_vector is not None:
        embedding_matrix[i] = embedding_vector

# === Rebuild Model Architecture ===
inputs1 = Input(shape=(2048,))
fe1 = Dropout(0.5)(inputs1)
fe2 = Dense(256, activation='relu')(fe1)

inputs2 = Input(shape=(max_length,))

embedding_layer = Embedding(vocab_size, embedding_dim, mask_zero=True)
embedding_layer.build((None,))  # Needed to allow set_weights before model call
embedding_layer.set_weights([embedding_matrix])
embedding_layer.trainable = True

se1 = embedding_layer(inputs2)
se2 = Dropout(0.5)(se1)
se3 = LSTM(256)(se2)

# se1 = Embedding(vocab_size, embedding_dim, mask_zero=True)(inputs2)
# se1.trainable = False
# se1.set_weights([embedding_matrix])
# se2 = Dropout(0.5)(se1)
# se3 = LSTM(256)(se2)

decoder1 = add([fe2, se3])
decoder2 = Dense(256, activation='relu')(decoder1)
outputs = Dense(vocab_size, activation='softmax')(decoder2)

model = Model(inputs=[inputs1, inputs2], outputs=outputs)
model.compile(loss='categorical_crossentropy', optimizer='adam')
from tensorflow.keras.applications.inception_v3 import InceptionV3, preprocess_input
from tensorflow.keras.preprocessing import image
from tensorflow.keras.models import Model

# Load InceptionV3 model
base_model = InceptionV3(weights='imagenet')
model_incep = Model(base_model.input, base_model.layers[-2].output)

# === Load Only Weights ===
model.load_weights(r'C:\Users\MANJUSREE\OneDrive\Desktop\oct image detection\model_try_Final_1028.keras')  # Change path if needed
def extract_features_new(img_path):
    img = image.load_img(img_path, target_size=(299, 299))
    img_array = image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = preprocess_input(img_array)
    features = model_incep.predict(img_array)
    return features
def sample_with_top_k(preds, k=10, temperature=1.0):
    # Get top k indices
    sorted_indices = np.argsort(preds)[-k:]
    top_preds = preds[sorted_indices]
    
    # Apply temperature
    top_preds = np.log(top_preds + 1e-10) / temperature
    exp_preds = np.exp(top_preds)
    top_preds = exp_preds / np.sum(exp_preds)

    # Sample from the top-k distribution
    next_word_idx = np.random.choice(sorted_indices, p=top_preds)
    return next_word_idx


def generate_caption_beam_search(model, photo, wordtoix, ixtoword, max_length, beam_index=3):
    start = [wordtoix["startseq"]]
    sequences = [[start, 0.0]]  # [sequence, score]

    while len(sequences[0][0]) < max_length:
        all_candidates = []
        for seq, score in sequences:
            sequence = pad_sequences([seq], maxlen=max_length, padding='post')
            preds = model.predict([photo, sequence], verbose=0)[0]
            top_preds = np.argsort(preds)[-beam_index:]

            for word in top_preds:
                new_seq = seq + [word]
                new_score = score + np.log(preds[word] + 1e-10)
                all_candidates.append([new_seq, new_score])

        # Sort all candidates by score
        ordered = sorted(all_candidates, key=lambda tup: tup[1], reverse=True)
        sequences = ordered[:beam_index]

    # Choose the best sequence
    final_seq = sequences[0][0]
    final_caption = [ixtoword.get(idx, '') for idx in final_seq]
    
    # Remove startseq and everything after endseq
    final_caption = final_caption[1:]
    if 'endseq' in final_caption:
        final_caption = final_caption[:final_caption.index('endseq')]

    return ' '.join(final_caption)


def generate_caption_from_image_path_beam(img_path, beam_index=3):
    feature = extract_features_new(img_path)
    caption = generate_caption_beam_search(model, feature, wordtoix, ixtoword, max_length, beam_index)
    print(f"\nImage Path: {img_path}")
    print("Beam Search Caption:", caption)