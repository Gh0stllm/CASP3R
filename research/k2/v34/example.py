"""A synthetic travel-planning conversation. No checkpoint or answer table needed."""
story = [
    'We are taking the train to Kochi on Saturday. I booked a room at the Lotus Inn. My dog is named Pixel and he is coming too.',
    'That sounds like a fun trip. What else do you have planned?',
    'First we will walk along the waterfront and have coffee. My sister will meet us near the old bridge at noon. She is bringing her camera.',
    'Do you already have plans for dinner?',
    'We will have dinner at the hotel after the boat ride. On Sunday we will catch the afternoon train home.'
]
questions = ['What is the name of my dog?', 'Which hotel did I book?', 'Where are we going?']
def frame(history, question):
    return ['Context: '+'\n'.join(history)+'\nQuestion: '+question+'\nGive only the answer.']
