import numpy as np
import matplotlib.pyplot as plt 
from DeepReinforcementLearning import *

try:
    print("Loading data")
    from keras.datasets import mnist
    #load mnist data 
    (trainingData, trainingOutputUnsorted), (testingData, testingOutputUnsorted) = mnist.load_data()

    #format and normalise training input
    trainingData = trainingData.reshape(60000, 28, 28, 1)
    trainingData = trainingData.astype("float32")
    trainingData /= 255

    #format training output by converting number into array of length 10 with a 1 responding to the number stored
    trainingOutput = []
    for answer in trainingOutputUnsorted:
        temp = []
        for i in range(10):
            if answer == i:
                temp.append(1)
            else:
                temp.append(0)
        trainingOutput.append(temp)
    trainingOutput = np.array(trainingOutput)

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

    #set parameter values 
    batchSize = 100
    batchNum = int(len(trainingData) / batchSize)
    inputSize = trainingData.shape[1]
    inputDepth = trainingData.shape[3]
    kernelSize = 5
    kernelNum = 3
    stride = 1
    epochs = 35

    #define CNN structure 
    net = neuralNetwork(mse, msePrime)
    net.add(convolutionLayer(batchSize, inputSize, inputDepth, kernelSize, kernelNum, stride))
    outputSize = net.layers[0].outputSize
    net.add(reshapeLayer((batchSize, outputSize, outputSize, kernelNum), (batchSize, outputSize*outputSize*kernelNum)))
    net.add(FCLayer(outputSize*outputSize*kernelNum, 100))
    net.add(activationLayer(tanh, tanhPrime))
    net.add(FCLayer(100, 50))
    net.add(activationLayer(tanh, tanhPrime))
    net.add(FCLayer(50, 10))
    net.add(activationLayer(tanh, tanhPrime))

    epochArray = np.linspace(1, epochs, epochs)
    errArray = np.zeros((epochs), dtype="float32")

    #train 
    for e in range(epochs):
        err = 0
        for i in range(int(batchNum)):
            #calculate start index and end index of batch
            startIndex = batchSize * i
            endIndex = startIndex + batchSize

            #forward propagate 
            output = net.forward(trainingData[startIndex:endIndex])

            #calculate error
            err += net.loss(output, trainingOutput[startIndex:endIndex])

            #back propagate
            net.backward(output, trainingOutput[startIndex:endIndex], learningRate=0.01)

        #calculate average err and display 
        err /= batchNum
        errArray[e] = err
        print(f"Epoch: {e+1}       Error: {err}")

except KeyboardInterrupt:
    print("Stopped")
    
#save 
net.save("architecture")

#update attributes to work with different batch size
dim = net.layers[0].output.shape
net.layers[0].output = np.zeros((10000, dim[1], dim[2], dim[3]), dtype="float32")
net.layers[1].inputSize = dim
net.layers[1].outputSize = (10000, dim[1] * dim[2] * dim[3])

#test
#obtain results by passing data through network
results = net.forward(testingData)
totalCorrect = 0
for i in range(len(results)):
    #check whether result is correct according to expected out
    if results[i].argmax() == testingOutput[i].argmax():
        totalCorrect += 1

#display accuracy of test to user
print(f"Accuracy: {totalCorrect/len(results)}")

#display graph of error vs epoch 
plt.plot(epochArray, errArray)
plt.xlabel("Epoch Num")
plt.ylabel("Avg Error")
plt.show()
