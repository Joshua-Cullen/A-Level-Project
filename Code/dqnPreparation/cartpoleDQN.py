import numpy as np 
import math
import matplotlib.pyplot as plt 
import gymnasium as gym
from collections import deque
import random 

def adam(prevM, prevV, error, beta1, beta2, time, e):
    m = beta1 * prevM + (1 - beta1) * error
    v = beta2 * prevV + (1 - beta2) * np.power(error, 2)
    mHat = m / (1 - beta2**(time+0.1))
    vHat = v / (1 - beta2**(time+0.1))

    error = mHat / (np.sqrt(vHat) + e)
    
    return error, m, v

class neuralNetwork:
    def __init__(self, loss, lossPrime):
        self.layers = []

        self.loss = loss
        self.lossPrime = lossPrime

    def add(self, layer):
        #adds a layer to the network
        self.layers.append(layer)

    def forward(self, input):
        #passes through the neural network to generate prediction
        output = input
        for layer in self.layers:
            output = layer.forwardPropagate(output)

        return output
    
    def backward(self, actualOutput, expectedOutput, learningRate, beta1, beta2, e):
        #passes backward through neural network to update netwoark based off actual and expected output
        error = self.lossPrime(actualOutput, expectedOutput)
        for layer in reversed(self.layers):
            error = layer.backPropagate(error, learningRate, beta1, beta2, e)

    def updateParameters(self, copyModel):
        #loop through layers making parameters equal
        for index, copyLayer in enumerate(copyModel.layers):
            #if layer is a fully connected layer then copy the weights and biases 
            if isinstance(copyLayer, FCLayer):
                self.layers[index].weights = np.copy(copyLayer.weights)
                self.layers[index].bias = np.copy(copyLayer.bias)
                

class FCLayer:
    def __init__(self, inputSize, outputSize):
        #generate weights matrix of size inputSize x outputSize between -0.5 and 0.5
        self.weights = np.random.rand(inputSize, outputSize) - 0.5
        #generate bias matrix of size 1 x output between -0.5 and 0.5
        self.bias = np.random.rand(1, outputSize) - 0.5

        #used to store previous values for adam optimizer 
        self.prevWeightsM = np.zeros((inputSize, outputSize), dtype="float32")
        self.prevWeightsV = np.zeros((inputSize, outputSize), dtype="float32")

        self.prevBiasM = np.zeros((1, outputSize), dtype="float32")
        self.prevBiasV = np.zeros((1, outputSize), dtype="float32")

        #records time for adam optimizer 
        self.time = 1

    def forwardPropagate(self, input):
        #save input as attribute in class for backpropagation
        self.input = input

        #calculate output of layer and return to pass to next layer 
        return np.dot(input, self.weights) + self.bias 
    
    def backPropagate(self, outputError, learningRate, beta1, beta2, e):
        #calculate the error in the input, weights and biases
        inputError = np.dot(outputError, self.weights.T)
        weightsError = np.dot(self.input.T, outputError)
        biasError = np.sum(outputError, 0)

        #update weights and bias using learning rate and adam optimizer 
        #weightsError, self.prevWeightsM, self.prevWeightsV = adam(self.prevWeightsM, self.prevWeightsV, weightsError, beta1, beta2, self.time, e)
        #biasError, self.prevBiasM, self.prevBiasV = adam(self.prevBiasM, self.prevBiasV, biasError, beta1, beta2, self.time, e)
        #self.time += 1

        self.weights -= learningRate * weightsError
        self.bias -= learningRate * biasError

        #return input error to passed to next layer as output error
        return inputError

class convolutionLayer:
    def __init__(self, batchSize, inputSize, inputDepth, kernelSize, kernelNum, stride):
        #store parameters passed through in class 
        self.batchSize = batchSize
        self.inputSize = inputSize
        self.inputDepth = inputDepth
        self.kernelSize = kernelSize 
        self.kernelNum = kernelNum
        self.stride = stride

        #calculate output size 
        self.outputSize = int(1 + (inputSize - kernelSize) / stride)

        #create kernel and bias matrices
        self.kernel = np.random.rand(kernelNum, kernelSize, kernelSize, inputDepth) - 0.5
        self.bias = np.random.rand(self.outputSize, self.outputSize, kernelNum) - 0.5

        #create empty output matrix
        self.output = np.zeros((batchSize, self.outputSize, self.outputSize, kernelNum), dtype="float32")

        #create empty kernel error matrix 
        self.kernelError = np.zeros((kernelNum, kernelSize, kernelSize, inputDepth), dtype="float32")

    def forwardPropagate(self, input):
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
                    self.output[:, y, x, kernelIndex] = calc

        #add bias to the output 
        self.output += self.bias 

        #return the output passing it to the next layer
        return self.output
    
    def backPropagate(self, outputError, learningRate, beta1, beta2, e):
        for y in range(self.kernelSize):
            yMin = y * self.stride
            yMax = yMin + self.kernelSize

            for x in range(self.kernelSize):
                xMin = x * self.stride
                xMax = xMin + self.kernelSize 

                for channelIndex in range(self.inputDepth):
                    calc = np.sum(input[:, yMin:yMax, xMin:xMax, channelIndex, np.newaxis] * outputError, axis=(0,1,2))
                    self.kernelError[:, y, x, channelIndex] = calc

        biasError = np.sum(outputError, axis=0)

        self.bias -= biasError * learningRate
        self.kernel -= self.kernelError * learningRate

        return None
    
class activationLayer:
    def __init__(self, activationFunc, activationFuncPrime):
        #store the functions used for forward and backward propagation
        self.activationFunc = activationFunc
        self.activationFuncPrime = activationFuncPrime

    def forwardPropagate(self, input):
        #save input as attribute in class for backpropagation
        self.input = input 
    
        #pass data through activation func and return as input to next layer
        return self.activationFunc(input)
    
    def backPropagate(self, outputError, learningRate, beta1, beta2, e):
        #return the value of passing the input through the activation prime func and multiply by outputError 
        return self.activationFuncPrime(self.input) * outputError
    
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

    def setParameters(self, batchSize, learningRate, gamma, epsilon, epsilonDecay, epsilonMin, targetModelUpdateRate, beta1, beta2, e):
        #sets the required parameters to allow the agent to train 
        self.batchSize = batchSize
        self.learningRate = learningRate
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilonDecay = epsilonDecay
        self.epsilonMin = epsilonMin
        self.targetModelUpdateRate = targetModelUpdateRate
        self.beta1 = beta1
        self.beta2 = beta2
        self.e = e 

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

        qValues = self.model.forward(state)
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
            self.model.backward(currentQValues, target, self.learningRate, self.beta1, self.beta2, self.e)

    def decay(self):
        #decay epsilon
        if self.epsilon > self.epsilonMin:
            self.epsilon *= self.epsilonDecay

#create the policy model and target model
#the policy model has an input size of 4, 2 hidden layers of size 24 and an output size of 2
model = neuralNetwork(loss=mse, lossPrime=msePrime)
model.add(FCLayer(4, 24))
model.add(activationLayer(relu, reluPrime))
model.add(FCLayer(24, 24))
model.add(activationLayer(relu, reluPrime))
model.add(FCLayer(24, 2))

targetModel = neuralNetwork(loss=mse, lossPrime=msePrime)
targetModel.add(FCLayer(4, 24))
targetModel.add(activationLayer(relu, reluPrime))
targetModel.add(FCLayer(24, 24))
targetModel.add(activationLayer(relu, reluPrime))
targetModel.add(FCLayer(24, 2))

#initialise agent
agent = dqnAgent(model, targetModel)

#set parameters of agent
epochs = 200
avgReward = 10
agent.setParameters(
    batchSize = 20,
    learningRate = 0.0005, 
    gamma = 0.99,
    epsilon = 1,
    epsilonDecay = 0.997,
    epsilonMin = 0.01,
    targetModelUpdateRate = 4,
    beta1 = 0.9,
    beta2 = 0.999,
    e = 1e-8
)

#initialise environment
env = gym.make("CartPole-v1")

#create arrays for plotting
avgTimestepArray = np.zeros((epochs // avgReward)+1, dtype="float32")
epochArray = np.linspace(1, epochs, epochs)

try:
    timestep = 0
    #repeat the environment a set number of times
    for e in range(epochs):
        seed = random.randint(0, 1000)
        state, _ = env.reset(seed = seed)
        
        state = np.array([state])
        terminated = False
        truncated = False

        #loop until the environment ends
        while not(terminated or truncated):
            #increment timestep to record progress
            timestep += 1

            #pass state to policy network to decide action to take
            action = agent.pickAction(state)

            #pass the action to open AI gym environment and return new state, reward and whether finished
            newState, reward, terminated, truncated, _ = env.step(action) 
            newState = np.array([newState])

            #save the transition in replay memory
            agent.saveTransition(state, action, reward, newState, terminated)

            #call experience replay to train agent on previous data 
            agent.experienceReplay()

            #decay parameters
            agent.decay()

            #set the current state to the new state to progress 
            state = newState

        #every n epochs, reset count and update target model to have identical parameters as model
        if e % agent.targetModelUpdateRate == 0:
            agent.targetModel.updateParameters(agent.model)

        if (e+1) % avgReward == 0:
            avgTimestepArray[(e+1) // avgReward] = timestep / avgReward
            timestep = 0 

        print(f"Epoch {e+1} complete")

except KeyboardInterrupt:
    pass

#test
try:
    env = gym.make("CartPole-v1", render_mode="human")
    agent.epsilon = 0

    for e in range(10):
        timestep = 0

        seed = random.randint(0, 1000)
        state, _ = env.reset(seed = seed)
            
        state = np.array([state])
        terminated = False
        truncated = False

        while not(terminated or truncated):
            timestep += 1
            action = agent.pickAction(state)
            newState, reward, terminated, truncated, _ = env.step(action) 
            newState = np.array([newState])

            state = newState

        print(f"Test {e+1}          Timestep: {timestep}")
except KeyboardInterrupt:
    pass

#plot graph to see results
plt.xlabel("Epoch Num")
plt.ylabel("Timestep")
plt.plot(avgTimestepArray)
plt.show()
