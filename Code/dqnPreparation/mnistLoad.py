import numpy as np
import matplotlib.pyplot as plt 
from DeepReinforcementLearning import *

print("Loading data")
from keras.datasets import mnist
#load mnist data 
(trainingData, trainingOutputUnsorted), (testingData, testingOutputUnsorted) = mnist.load_data()

#format and normalise testing input 
testingData = testingData.reshape(10000, 28, 28, 1)
testingData = testingData.astype("float32")
testingData /= 255

#format testing output by converting number into array of length 10 with a 1 responding to the number stored
testingOutput = []
for answer in testingOutputUnsorted:
    temp = []
    for i in range(10):
        if answer == i:
            temp.append(1)
        else:
            temp.append(0)
    testingOutput.append(temp)
testingOutput = np.array(testingOutput)

#load network 
print("Loading net")
net = neuralNetwork()
net.load("architecture/architecture.txt")

#update attributes to work with different batch size
dim = net.layers[0].output.shape
net.layers[0].output = np.zeros((10000, dim[1], dim[2], dim[3]), dtype="float32")
net.layers[1].inputSize = dim
net.layers[1].outputSize = (10000, dim[1] * dim[2] * dim[3])

#test
#obtain results by passing data through network
results = net.forward(testingData[0:10000])
totalCorrect = 0
for i in range(len(results)):
    #check whether result is correct according to expected out
    if results[i].argmax() == testingOutput[i].argmax():
        totalCorrect += 1

#display accuracy of test to user
print(f"Accuracy: {totalCorrect/len(results)}")
