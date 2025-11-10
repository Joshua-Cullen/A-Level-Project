import numpy as np
import random 
from collections import deque 

class neuralNetwork:
    def __init__(self, loss=None, lossPrime=None):
        self.layers = []

        self.loss = loss
        self.lossPrime = lossPrime

    def add(self, layer):
        #adds a layer to the network
        self.layers.append(layer)

    def forward(self, input, predict=False):
        output = input

        #loop through each layer and pass the input data into this layer
        for layer in self.layers:
            #pass the data through this layer
            output = layer.forwardPropagate(output, predict)
            #the output of this layer becomes the input data for the next layer

        #return result to show prediction from model
        return output
    
    def backward(self, actualOutput, expectedOutput, learningRate, predict=False):
        #calculate the gradient with respect to to the output using the loss prime function
        error = self.lossPrime(actualOutput, expectedOutput)

        #loop through each layer in the model backwards 
        for layer in reversed(self.layers):
            #calculate the e
            error = layer.backPropagate(error, learningRate, predict)

    def load(self, filepath):
        #open the architecture file 
        file = open(filepath, "r")

        #loop through each line reading
        line = file.readline()
        while line != "":
            #take data from file and clean and format
            cleanedLine = line.strip()
            layerType, parameters, layerFilepath = cleanedLine.split("-")

            #use loadMap dictionary to convert string into class instantiation
            layerClass = loadMap[layerType]

            #get each parameter which are separated by "/"
            parameters = parameters.split("/")

            #add layers to neural net formatting each parameter to pass to class
            if layerClass == FCLayer:
                self.add(FCLayer(filepath=layerFilepath))
                
            elif layerClass == convolutionLayer:
                inputSize = int(parameters[0])
                stride = int(parameters[1])
                self.add(convolutionLayer(inputSize=inputSize, stride=stride, filepath=layerFilepath))

            elif layerClass == activationLayer:
                activFunc, activFuncPrime = loadMap[parameters[0]]
                self.add(activationLayer(activFunc, activFuncPrime)) 

            elif layerClass == reshapeLayer:
                inputSize = eval(parameters[0])
                outputSize = eval(parameters[1])
                self.add(reshapeLayer(inputSizePredict=inputSize, outputSizePredict=outputSize))

            #read the next line in the file
            line = file.readline()

        #close the file 
        file.close()

    def save(self, filepath):
        #open/create the architecture file and clear any current contents in it
        architectureFile = open(filepath+"/architecture.txt", "w")

        #loop through each layer calling the save method 
        for index, layer in enumerate(self.layers):
            layer.save(architectureFile, filepath, index)

        #close the file 
        architectureFile.close()

    def updateParameters(self, copyModel):
        #loop through layers making parameters equal
        for index, copyLayer in enumerate(copyModel.layers):
            #if layer is a fully connected layer then copy the weights and biases 
            if isinstance(copyLayer, FCLayer):
                self.layers[index].weights = np.copy(copyLayer.weights)
                self.layers[index].bias = np.copy(copyLayer.bias)
                

class FCLayer:
    def __init__(self, inputSize=None, outputSize=None, filepath=None):
        if filepath == None:
            #generate weights matrix of size inputSize x outputSize between -0.5 and 0.5
            self.weights = np.random.rand(inputSize, outputSize) - 0.5
            #generate bias matrix of size 1 x output between -0.5 and 0.5
            self.bias = np.random.rand(1, outputSize) - 0.5

        else:
            #load data and set to required attributes
            data = np.load(filepath)
            self.weights = data["weights"] 
            self.bias = data["bias"]

    def forwardPropagate(self, input, predict):
        #save input as attribute in class for backpropagation
        self.input = input

        #calculate output of layer and return to pass to next layer 
        return np.dot(input, self.weights) + self.bias 
    
    def backPropagate(self, outputError, learningRate, predict):
        #calculate the error in the input, weights and biases
        inputError = np.dot(outputError, self.weights.T)
        weightsError = np.dot(self.input.T, outputError)
        biasError = np.sum(outputError, 0)

        self.weights -= learningRate * weightsError
        self.bias -= learningRate * biasError

        #return input error to passed to next layer as output error
        return inputError

    def save(self, architectureFile, filepath, layerPos):
        #define the file name that will store weights and bias
        #I use the layerPos (index) of the layer in self.layers to ensure that file names are unique
        saveFile = f"{filepath}/FCLayer{layerPos}.npz"
        #write to architecture file the class type, paramaters and the file location 
        architectureFile.write(f"FCLAYER--{saveFile}\n")
        #write to the save file the weights and bias
        np.savez(saveFile, weights=self.weights, bias=self.bias) 
        

class convolutionLayer:
    def __init__(self, batchSize=1, inputSize=None, inputDepth=None, kernelSize=None, kernelNum=None, stride=1, filepath=None):
        self.stride = stride
        self.inputSize = inputSize 
        
        if filepath == None:
            #store parameters passed through in class 
            self.inputDepth = inputDepth
            self.kernelSize = kernelSize 
            self.kernelNum = kernelNum
    
            #calculate output size 
            self.outputSize = int(1 + (inputSize - kernelSize) / stride)
    
            #create kernel and bias matrices
            self.kernel = np.random.rand(kernelNum, kernelSize, kernelSize, inputDepth) - 0.5
            self.bias = np.random.rand(self.outputSize, self.outputSize, kernelNum) - 0.5
    
            #create empty output matrix (for training and predicting)
            self.outputTrain = np.zeros((batchSize, self.outputSize, self.outputSize, kernelNum), dtype="float32")
            self.outputPredict = np.zeros((1, self.outputSize, self.outputSize, kernelNum), dtype="float32")
    
            #create empty kernel error matrix 
            self.kernelError = np.zeros((kernelNum, kernelSize, kernelSize, inputDepth), dtype="float32")

        else:
            #if data is loaded no backpropagation is required, dont need kernel error 
            data = np.load(filepath)
            self.kernel = data["kernel"]
            self.bias = data["bias"]

            #get kernelSize and kernelNum from loaded kernel to calculate output size
            self.kernelSize = self.kernel.shape[1]
            self.kernelNum = self.kernel.shape[0]

            #calculate output size and generate output matrix
            self.outputSize = int(1 + (inputSize - self.kernelSize) / stride)

            self.outputPredict = np.zeros((batchSize, self.outputSize, self.outputSize, self.kernelNum), dtype="float32")

    def forwardPropagate(self, input, predict):
        #store the input for backpropagation
        self.input = input

        #loop through all possible kernel positions on the data
        for y in range(self.outputSize):
            #calculate the range of y's to be extracted
            yMin = y * self.stride
            yMax = yMin + self.kernelSize

            for x in range(self.outputSize):
                #calculate the range of x's to be extracted
                xMin = x * self.stride
                xMax = xMin + self.kernelSize

                #loop through each kernel performing and storing the calculation
                for kernelIndex in range(self.kernelNum):
                    #calculate output for the subset of data and store in correct place in output 
                    calc = np.sum(input[:, yMin:yMax, xMin:xMax] * self.kernel[kernelIndex], axis=(1,2,3))
                    
                    if predict:
                        self.outputPredict[:, y, x, kernelIndex] = calc
                    else:
                        self.outputTrain[:, y, x, kernelIndex] = calc

        if predict:
            #if predicting, use predicting output 
            #add bias to the output 
            self.outputPredict += self.bias 

            #return the output passing it to the next layer
            return self.outputPredict
        else:
            #if training, use training output 
            #add bias to the output 
            self.outputTrain += self.bias 

            #return the output passing it to the next layer
            return self.outputTrain
    
    def backPropagate(self, outputError, learningRate, predict):
        #loop through all possible kernel positions on the data
        for y in range(self.kernelSize):            
            #calculate the range of y's to be extracted
            yMin = y * self.stride
            yMax = yMin + self.outputSize

            for x in range(self.kernelSize):        
                #calculate the range of x's to be extracted
                xMin = x * self.stride
                xMax = xMin + self.outputSize 

                #loop through each channel/depth and store the calculation in the kernelError matrix
                for channelIndex in range(self.inputDepth):
                    calc = np.sum(self.input[:, yMin:yMax, xMin:xMax, channelIndex, np.newaxis] * outputError, axis=(0,1,2))
                    self.kernelError[:, y, x, channelIndex] = calc
        
        #calculate bias error by summing the output error
        biasError = np.sum(outputError, axis=0)

        #update kernels and biases using learning rate 
        self.bias -= biasError * learningRate
        self.kernel -= self.kernelError * learningRate

        #return none as no input error passed back. Not needed as convolution layer is the first layer in the network
        return None

    def save(self, architectureFile, filepath, layerPos):
        #define the file name that will store weights and bias
        #I use the layerPos (index) of the layer in self.layers to ensure that file names are unique
        saveFile = f"{filepath}/ConvolutionLayer{layerPos}.npz"
        #write to architecture file the class type, paramaters and the file location
        architectureFile.write(f"CONVLAYER-{self.inputSize}/{self.stride}-{saveFile}\n")
        #write to the save file the weights and bias
        np.savez(saveFile, kernel=self.kernel, bias=self.bias) 
    
class reshapeLayer:
    def __init__(self, inputSizeTrain=None, outputSizeTrain=None, inputSizePredict=None, outputSizePredict=None):
        #store input and output sizes for training
        self.inputSizeTrain = inputSizeTrain
        self.outputSizeTrain = outputSizeTrain

        #stoer input and output sizes for predicting
        self.inputSizePredict = inputSizePredict
        self.outputSizePredict = outputSizePredict

    def forwardPropagate(self, input, predict):
        #convert shape to output 
        if predict:
            #if predicting, then convert to predicting output 
            return input.reshape(self.outputSizePredict)
        else:
            #if training, then convert to training output 
            return input.reshape(self.outputSizeTrain) 
    
    def backPropagate(self, outputError, learningRate, predict):
        #convert shape to input 
        if predict:
            #if predicting, then convert to predicting input 
            return outputError.reshape(self.inputSizePredict)
        else:
            #if training, then convert to training input 
            return outputError.reshape(self.inputSizeTrain)

    def save(self, architectureFile, filepath, layerPos):
        #calculate parameters 
        inputSize = (1, self.inputSizeTrain[1], self.inputSizeTrain[2], self.inputSizeTrain[3])
        outputSize = (1, self.outputSizeTrain[1])
        #write to architecture file the class type, paramaters and the file location
        architectureFile.write(f"RESHAPELAYER-{inputSize}/{outputSize}-\n")
    
class activationLayer:
    def __init__(self, activationFunc, activationFuncPrime):
        #store the functions used for forward and backward propagation
        self.activationFunc = activationFunc
        self.activationFuncPrime = activationFuncPrime

    def forwardPropagate(self, input, predict):
        #save input as attribute in class for backpropagation
        self.input = input 
    
        #pass data through activation func and return as input to next layer
        return self.activationFunc(input)
    
    def backPropagate(self, outputError, learningRate, predict):
        #return the value of passing the input through the activation prime func and multiply by outputError 
        return self.activationFuncPrime(self.input) * outputError

    def save(self, architectureFile, filepath, layerPos):
        #write to architecture file the class type, paramaters and the file location
        architectureFile.write(f"ACTIVLAYER-{self.activationFunc.__name__}-\n")
    
def mse(actualOutput, expectedOutput):
    #calculate the mean squared error and return used for evaluating network performance
    return np.mean(np.power(expectedOutput - actualOutput, 2))

def msePrime(actualOutput, expectedOutput):
    #calculate mean squared error derivate and return to passed as output error to last layer
    return (2 / actualOutput.shape[1]) * (actualOutput - expectedOutput)

def tanh(x):
    return np.tanh(x)

def tanhPrime(x):
    return 1 - np.tanh(x)**2

def relu(x):
    return abs(x) * (x > 0)

def reluPrime(x):
    return (x >= 0).astype(x.dtype)

class dqnAgent:
    def __init__(self, model, targetModel):
        #deque data structure used for replay memory
        self.replayMemory = deque([], maxlen=100000)

        #copy weights and biases from model over to target model so identical
        self.model = model
        self.targetModel = targetModel
        self.targetModel.updateParameters(self.model)

        #update parameters in target model so weights and biases are identical to model
        self.targetModel.updateParameters(self.model)

    def setParameters(self, batchSize, learningRate, gamma, epsilon, epsilonDecay, epsilonMin, targetModelUpdateRate):
        #sets the required parameters to allow the agent to train 
        self.batchSize = batchSize
        self.learningRate = learningRate
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilonDecay = epsilonDecay
        self.epsilonMin = epsilonMin
        self.targetModelUpdateRate = targetModelUpdateRate

    def epsilonGreedyPolicy(self, qValues):
        #picks an action using epsilon greedy policy
        #generate random value 
        p = random.random()

        if p > self.epsilon:
            #return action with maximum q value
            return self.greedyPolicy(qValues)
        else:
            #return random action
            return random.randint(0, qValues.shape[1]-1)

    def greedyPolicy(self, qValues):
        #picks an action with the maximum q value
        return np.argmax(qValues)

    def pickAction(self, state):
        #pass state through model to generate q values and select action using epsilon greedy policy 
        #qValues = self.model.forward(state, predict=True)
        qValues = self.model.forward(state, predict=True)
        action = self.epsilonGreedyPolicy(qValues)

        return action
    
    def saveTransition(self, state, action, reward, newState, done):
        #saves transition in replay memory to be used for training
        self.replayMemory.append([state, action, reward, newState, done])

    def experienceReplay(self):
        #check if replay memory is big enough yet 
        if len(self.replayMemory) >= self.batchSize:
            #select a random sample from replay memory of size batchSize
            batch = random.sample(self.replayMemory, self.batchSize)

            #convert batch into a useful format that can be processed
            stateBatch = np.sum(np.array([transition[0] for transition in batch]), axis=1)
            actionBatch = [transition[1] for transition in batch]
            rewardBatch = [transition[2] for transition in batch]
            newStateBatch = np.sum(np.array([transition[3] for transition in batch]), axis=1)
            doneBatch = [transition[4] for transition in batch]

            #generate q values of current state
            currentQValues = self.model.forward(stateBatch)
            #find the maximum q value of the next state using the target model 
            nextMaxQVal = np.max(self.targetModel.forward(newStateBatch), axis=1)

            #copy the matrix currentQValues and store as the target
            target = np.copy(currentQValues)

            #loop through batch updating target so that the action selected has target defined by bellman equation
            for index in range(self.batchSize):
                actionSelected = actionBatch[index]

                if doneBatch[index]:
                    #if environment finished on this state, then do not use bellman equation
                    target[index][actionSelected] = rewardBatch[index]
                else:
                    #if environment not finished on this state, then use bellman equation
                    target[index][actionSelected] = rewardBatch[index] + self.gamma * nextMaxQVal[index]

            #backpropagate the model using mini-batch training to update parameters
            self.model.backward(currentQValues, target, self.learningRate)

    def decay(self):
        #decay epsilon
        if self.epsilon > self.epsilonMin:
            self.epsilon *= self.epsilonDecay

loadMap = {
    "FCLAYER": FCLayer,
    "CONVLAYER": convolutionLayer,
    "ACTIVLAYER": activationLayer,
    "RESHAPELAYER": reshapeLayer,
    "tanh": (tanh, tanhPrime),
    "relu": (relu, reluPrime)
}




