import random, time 
import numpy as np 
from collections import deque
import matplotlib.pyplot as plt
from DeepReinforcementLearning import *
import math 

def generateBubbleCoords(shipPos):
        #generate bubble around the ship (to stop ships touching each other)
        bubbleCoords = []
        
        #boolean variable is True if ship is horizontal
        horizontal = shipPos[0][1] == shipPos[1][1]
        startX, startY = shipPos[0]
        endX, endY = shipPos[-1]
    
        #find the 'bubble' coordinates at ends of ship
        if horizontal:
            coords = [(startX-1, y) for y in range(startY-1, startY+2)] 
            coords += [(endX+1, y) for y in range(endY-1, endY+2)]
    
        else:
            coords = [(x, startY-1) for x in range(startX-1, startX+2)] 
            coords += [(x, endY+1) for x in range(endX-1, endX+2)]
    
        #find the 'bubble' coordinates between ends of ship
        for [x,y] in shipPos:
            #generate coordinates
            if horizontal:
                coords.append((x, y-1))
                coords.append((x, y+1))
    
            else:
                coords.append((x-1, y))
                coords.append((x+1, y))
        
        #check if coordinates are valid and already in bubble 
        for coord in coords:
            if coord[0] >= 0 and coord[0] <= 9 and coord[1] >= 0 and coord[1] <= 9:
                bubbleCoords.append(coord)
        
        return bubbleCoords

class ship:
    def __init__(self, id, length):
        self.id = id
        self.length = length
        self.points = []

    def checkHit(self, coord):
        if coord in self.points:
            #if the ship has been hit, remove the point from points
            self.points.remove(coord)

            if len(self.points) == 0:
                #if all the ship's points have been hit, it has been sunk
                return "sunk"
            return "hit"
        
        #return none if the coord did not hit this specific ship 
        return None
        
class gameBoard():
    def __init__(self):
        self.board = [[cell(x,y) for x in range(10)] for y in range(10)]

    def cellsContain(self, coords):
        #check if cells contain a value other than None
        for coord in coords:
            if self.board[coord[1]][coord[0]].value != None:
                return True
        return False
    
    def changeCellContents(self, coords, newVal):
        #update the contents of certain cells to newVal
        for coord in coords:
            self.board[coord[1]][coord[0]].value = newVal

    def resetBoard(self):
        self.board = [[cell(x,y) for x in range(10)] for y in range(10)]

class cell:
    def __init__(self, x, y):
        self.value = None
        self.hit = False

class player:
    def __init__(self, id):
        self.ships = [ship("5", 5), 
                      ship("4", 4),
                      ship("3a", 3),
                      ship("3b", 3),
                      ship("2", 2)]
        self.board = gameBoard()

        self.msg = None

        self.id = id 

    def update(self, enemy):
        self.chooseSpot()
        enemy, finished = self.displayTurn(enemy)

        if finished:
            #If the game is over then call the train method to train on last turn
            #done is True as the game is over 
            self.train(done=True)
            return enemy, True 

        if self.terminated:
            #if the game is over because of an illegal move, then call the train method 
            #done is false as the AI did not win
            self.train()
            return enemy, True

        return enemy, False

    def displayTurn(self, enemy):
        #find the relevant ship and remove the point from the ship 
        for ship in enemy.ships:
            result = ship.checkHit(self.cell)
            if result == "hit":
                self.msg = "Hit"
                break
            elif result == "sunk":
                self.sunkShip = ship 
                enemy.ships.remove(ship)
                self.msg = "Sunk"
                break
                        
        if result == None:
            #the selected cell has missed all enemy ships 
            self.msg = "Miss"
            self.board.board[self.cell[1]][self.cell[0]].value = "miss"

        self.board.board[self.cell[1]][self.cell[0]].hit = True


        if len(enemy.ships) == 0:
            return enemy, True
        else:
            return enemy, False

class computer(player):
    def placeShips(self):
        for index,item in enumerate(self.ships):
            generatedPositions = []
            #loop through each ship that needs to be placed
        
            #loop through each cell and find any possible position 
            for y in range(10):
                for x in range(10):
                    if self.board.board[y][x].value == None:
                        #if cell is empty
                        possiblePos = []
                            
                        #check down
                        if (y-1) + item.length <= 9:
                            possiblePos.append([(x, newY) for newY in range(y, y+item.length)])
        
                        #check right
                        if (x-1) + item.length <= 9:
                            possiblePos.append([(newX, y) for newX in range(x, x+item.length)])
        
                        #remove any possible positions which already contain ships 
                        for position in possiblePos:
                            if self.board.cellsContain(position) == False:
                                generatedPositions.append(position)
                                
            #chooses a random ship position
            shipPos = generatedPositions[random.randint(0, len(generatedPositions)-1)]
    
            #find the 'bubble' coordinates
            bubbleCoords = generateBubbleCoords(shipPos)
    
            #place coordinates on game board with different value to none
            self.board.changeCellContents(bubbleCoords, item.id)
        
            #places ship on board
            self.board.changeCellContents(shipPos, item.id)

            #place ship (self.points now is used to store the cell coordinates)
            self.ships[index].points = []
            self.ships[index].origPoints = []
            for coord in shipPos:
                self.ships[index].points.append(coord)
                self.ships[index].origPoints.append(coord)    

class hard(computer):
    def __init__(self, id):
        #set up class with required attributes
        player.__init__(self, id)
        self.movesAvailable = [(x,y) for x in range(10) for y in range(10)]
        #boardData is used to store the current state of the board
        self.boardData = np.zeros((10, 10, 3), dtype="float32")
        #decides whether this is the first go of the game 
        self.firstTime = True
        self.terminated = False 

        self.numTurns = 0 

        #I store values for configuring the network as they are used multiple times 
        #this improves maintainability as I only have to change values in a single place 
        batchSize = 10
        convInputSize = 10
        convInputDepth = 3
        kernelSize = 5  
        kernelNum = 25
        stride = 1 
        fcOutputSize = 100 

        loss = mse 
        lossPrime = msePrime 

        #create the policy model and target model for the agent
        #both models have the same architecture
        model = neuralNetwork(loss, lossPrime)
        model.add(convolutionLayer(
            batchSize=batchSize,
            inputSize=convInputSize,
            inputDepth=convInputDepth,
            kernelSize=kernelSize,
            kernelNum=kernelNum,
            stride=stride)
        )
        #I access the attribute from the convolution layer outputSize
        #this is already calculated by the class so doesn't need to be calculated again here
        convOutputSize = model.layers[0].outputSize 
        #I can then also calculate the FC layer input size using convOutputSize 
        fcInputSize = convOutputSize**2 * kernelNum
        model.add(reshapeLayer(
            inputSizeTrain=(batchSize, convOutputSize, convOutputSize, kernelNum),
            outputSizeTrain=(batchSize, fcInputSize),
            inputSizePredict=(1, convOutputSize, convOutputSize, kernelNum),
            outputSizePredict=(1, fcInputSize))
        )
        model.add(FCLayer(
            inputSize=fcInputSize,
            outputSize=fcOutputSize
        ))

        #create the target model (identical to the model created above)
        targetModel = neuralNetwork(loss, lossPrime)
        targetModel.add(convolutionLayer(
            batchSize=batchSize,
            inputSize=convInputSize,
            inputDepth=convInputDepth,
            kernelSize=kernelSize,
            kernelNum=kernelNum,
            stride=stride)
        )
        targetModel.add(reshapeLayer(
            inputSizeTrain=(batchSize, convOutputSize, convOutputSize, kernelNum),
            outputSizeTrain=(batchSize, fcInputSize))
        )
        targetModel.add(FCLayer(
            inputSize=fcInputSize,
            outputSize=fcOutputSize
        ))

        #initialise agent 
        self.agent = dqnAgent(model, targetModel)
        
        #set required parameters for agent 
        self.agent.setParameters(
            batchSize=batchSize,
            learningRate = 0.005,
            gamma = 0.99,
            epsilon = 1,
            epsilonDecay = 0.997,
            epsilonMin = 0.01,
            targetModelUpdateRate = 10
        )    

    def updateBoardDataAndReward(self):
        #update board by setting new hits, misses and sinks to 1 on the correct depth of board
        if self.msg == "Miss":
            #miss, change on depth 0 
            self.boardData[self.cell[0], self.cell[1], 0] = 1
            self.reward = -1
        elif self.msg == "Hit":
            #hit, change on depth 1
            self.boardData[self.cell[0], self.cell[1], 1] = 1
            self.reward = 5
        elif self.msg == "Sunk":
            #also update the hit depth for the last hit that sunk the ship
            #change on depth 1 
            self.boardData[self.cell[0], self.cell[1], 1] = 1
            self.reward = 10

            #use the sunkShip attribute which stores ship just removed and set the relevant points to 1s
            for coord in self.sunkShip.origPoints:
                #change depth 2 
                self.boardData[coord[0], coord[1], 2] = 1

    def train(self, done=False):
        #store the state before the action was taken 
        state = np.array([self.boardData])

        #if the agent has finished the game and won, then reward is +100 
        if done:
            self.reward = 100

        #update the state and store under newState 
        if not self.terminated:
            self.updateBoardDataAndReward()
        newState = np.array([self.boardData])

        #save the transition in replay memory
        self.agent.saveTransition(state, self.action, self.reward, newState, (done or self.terminated))

        #call experience replay to train agent on previous data 
        self.agent.experienceReplay()

        #decay parameters
        self.agent.decay()

    def chooseNewSelectedCell(self):
        self.numTurns += 1
        #pass state to policy network to decide action to take
        self.action = self.agent.pickAction(np.array([self.boardData]))

        #convert single number between 0 and 99 into a coordinate (x, y)
        x = self.action % 10 
        y = self.action // 10

        #assign this coordinate to self.cell
        #this is the coordinate the computer has decided to hit
        self.cell = (x, y)

        #if cells are not in movesAvailable, then it is an illegal move
        if self.cell not in self.movesAvailable:
            #set the cell to the first cell of movesAvailable
            #this isn't used, only prevents errors  
            self.cell = self.movesAvailable[0] 
            #the game should now be terminated 
            self.terminated = True
            #set the reward to -100 for an illegal move to deter the AI from doing this
            self.reward = -100 

    def chooseSpot(self):
        if self.firstTime == False:
            #only train after the first turn
            self.train()
        #set firstTime to false after the first turn
        self.firstTime = False

        self.chooseNewSelectedCell()
        #set self.choosingSpot to false to indicate to algorithm has selected a spot 
        #displayTurn() method should now be called
        #This is used for comptability with the human class so they can have the same superclass - player 
        self.choosingSpot = False

        #remove cells that have been selected so that the computer does not select illegal moves 
        self.movesAvailable.remove(self.cell)

players = [hard("Agent"), hard("Agent enemy")]

#initialise variables used for data visualisation 
avgReward = 0
avgRewardData = []
avgNumTurns = -1
avgNumTurnsData = []
numGames = 10

try:
    for e in range(10000):
        startTime = time.time()
        #reset for next game
        players[1].board.resetBoard()
        players[1].ships = [ship("5", 5), 
                        ship("4", 4),
                        ship("3a", 3),
                        ship("3b", 3),
                        ship("2", 2)]
        players[1].placeShips()
        players[0].movesAvailable = [(x,y) for x in range(10) for y in range(10)]
        players[0].boardData = np.zeros((10, 10, 3), dtype="float32")
        players[0].firstTime = True
        players[0].terminated = False 
        players[0].numTurns = 0 
        running = True 

        #game loop
        numTurns = -1
        while running:
            #let agent take turn and train
            players[1], finished = players[0].update(players[1])
            running = not(finished)

            #if it is the not the first go in the game, then add the reward from the previous turn 
            if numTurns != -1:
                avgReward += players[0].reward

            #increment variables for numTurns
            numTurns += 1 
            avgNumTurns += 1

        if (e+1) % numGames == 0:
            #every numGames game calculate the average reward
            avgReward /= numGames
            avgNumTurns /= numGames

            #add this to a list to plot a graph
            avgRewardData.append(avgReward)
            avgNumTurnsData.append(avgNumTurns)

            print(f"Avg Reward - {avgReward}")

            #reset ready for next 10 games
            avgReward = 0
            avgNumTurns = -1

        print(f"Game {e+1} - Turns = {numTurns} - Terminated = {players[0].terminated}         Time = {(time.time() - startTime) / numTurns}")

#when the program is interupted or finishes, then display the training data in graphs for the user 
except KeyboardInterrupt:
    pass

try:
    #save the model under the specificied filename
    players[0].agent.model.save("architectureBattleshipsxx")
except:
    pass

#create x data which starts at 0, steps by 1,000 and goes up to 10,000
xData = np.linspace(0, 10000, int(10000/numGames))

#plot graph for num games vs average number of turns 
plt.subplot(1, 2, 1)
plt.plot(xData[:len(avgNumTurnsData)], avgNumTurnsData)
plt.ylabel("Average Number of Turns")
plt.xlabel("Number of Games")

#plot graph for num games vs average reward
plt.subplot(1, 2, 2)
plt.plot(xData[:len(avgRewardData)], avgRewardData)
plt.ylabel("Average Reward")
plt.xlabel("Number of Games")

#adjust subplot parameters so that they fit on the screen well 
plt.subplots_adjust(
    left=0.1,
    bottom=0.1,
    right=0.9,
    top=0.9,
    wspace=0.4,
    hspace=0.4
)

#display the graphs
plt.show()