import random, time 
import numpy as np 
from collections import deque
import matplotlib.pyplot as plt
from dqnTraining.DeepReinforcementLearning import *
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

        if finished or self.terminated:
            #If the game is over then call the train method to train on last turn
            #done is True as the game is over 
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
        self.terminated = False 
        self.firstTime = True 

        self.agent = dqnAgent(model=neuralNetwork(), targetModel=neuralNetwork())
        self.agent.model.load("architectureBattleshipsTest2Repeat/architecture.txt")
        self.agent.epsilon = 0    

    def updateBoardData(self):
        #update board by setting new hits, misses and sinks to 1 on the correct depth of board
        if self.msg == "Miss":
            #miss, change on depth 0 
            self.boardData[self.cell[0], self.cell[1], 0] = 1
        elif self.msg == "Hit":
            #hit, change on depth 1
            self.boardData[self.cell[0], self.cell[1], 1] = 1
        elif self.msg == "Sunk":
            #also update the hit depth for the last hit that sunk the ship
            #change on depth 1 
            self.boardData[self.cell[0], self.cell[1], 1] = 1

            #use the sunkShip attribute which stores ship just removed and set the relevant points to 1s
            for coord in self.sunkShip.origPoints:
                #change depth 2 
                self.boardData[coord[0], coord[1], 2] = 1

    def chooseNewSelectedCell(self):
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

    def chooseSpot(self):
        if self.firstTime == False:
            self.updateBoardData()
        self.firstTime = False 
        self.chooseNewSelectedCell()
        #set self.choosingSpot to false to indicate to algorithm has selected a spot 
        #displayTurn() method should now be called
        #This is used for comptability with the human class so they can have the same superclass - player 
        self.choosingSpot = False

        #remove cells that have been selected so that the computer does not select illegal moves 
        self.movesAvailable.remove(self.cell)

players = [hard("Agent"), hard("Agent enemy")]

avgNumTurns = 0 

numGames = 0 
for e in range(10000):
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
    players[0].terminated = False 
    players[0].firstTime = True 
    running = True 

    #game loop
    numTurns = -1
    while running:
        players[1], finished = players[0].update(players[1])
        running = not(finished)

        numTurns += 1 

    print(f"Game {e+1} - Turns = {numTurns}")
    if players[0].terminated == False:
        #only calculate average for games that weren't terminated
        avgNumTurns += numTurns 
        numGames += 1

print(f"Average number of turns to win = {avgNumTurns/numGames}")