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

        if finished:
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

class medium(computer):
    def __init__(self, id):
        player.__init__(self, id)
        
        self.movesAvailable = [(x,y) for x in range(10) for y in range(10)]
        self.firstHit = None
        self.lastHit = None
        self.queue = []
        self.orientation = [0,0]

    def chooseSpot(self):
        #call methods to process and select new spot 
        self.evaluateSelectedCell()
        self.chooseNewSelectedCell()

        #remove selected cell from list of possible locations and end turn
        self.movesAvailable.remove(self.cell)
        self.choosingSpot = False 

    def evaluateSelectedCell(self):
        if self.msg == "Hit":
            self.lastHit = self.cell
            
        if self.msg == "Hit" and self.firstHit == None:
            #when the computer first finds a hit location
            #add to a queue any possible coordinates around it to search for the ship 
            self.firstHit = (self.cell[0], self.cell[1])
            
            possQueue = [
                (self.cell[0]+1, self.cell[1]),
                (self.cell[0]-1, self.cell[1]),
                (self.cell[0], self.cell[1]+1),
                (self.cell[0], self.cell[1]-1),
            ]

            #only add coordinates that are stil valid (coordinate is in movesAvailable)
            for coord in possQueue:
                if coord in self.movesAvailable:
                    self.queue.append(coord)

        elif self.msg == "Hit" and self.firstHit != None and self.orientation == [0,0]:
            #when second hit found, work out the orientation vector of the ship by subtracting coordinates
            self.orientation[0] = self.cell[0] - self.firstHit[0]
            self.orientation[1] = self.cell[1] - self.firstHit[1]

        elif self.msg == "Miss" and self.firstHit != None and self.orientation != [0,0]:
            #if after orientation is discovered, a selected cell is a miss
            #then swap direction and start again from first hit
            self.orientation[0] = -self.orientation[0]
            self.orientation[1] = -self.orientation[1]

            self.lastHit = self.firstHit

        elif self.msg == "Sunk":
            #when the ship is sunk, reset all attributes 
            self.firstHit = None
            self.lastHit = None 
            self.queue = []
            self.orientation = [0,0]

    def chooseNewSelectedCell(self):
        if (self.msg == "Miss" or self.msg == "Sunk" or self.msg == None) and self.firstHit == None:
            #when ship has not been found, pick random coordinate from movesAvailable 
            self.cell = self.movesAvailable[random.randint(0, len(self.movesAvailable)-1)]

        if len(self.queue) != 0 and self.orientation == [0,0]:
            #when finding second hit, pick a random coordinate from the queue 
            self.cell = self.queue[random.randint(0, len(self.queue)-1)]
            self.queue.remove(self.cell)

        if self.firstHit != None and self.orientation != [0,0]:
            #if algorithm knows orientation, then find the next location by adding orientation vector onto lastHit
            self.cell = (self.lastHit[0] + self.orientation[0], self.lastHit[1] + self.orientation[1])

            if self.cell not in self.movesAvailable:
                #if this cell has already been selected
                #then swap direction and start again from first hit 
                self.orientation[0] = -self.orientation[0]
                self.orientation[1] = -self.orientation[1]

                self.lastHit = self.firstHit
                #reselect cell
                self.cell = (self.lastHit[0] + self.orientation[0], self.lastHit[1] + self.orientation[1])

players = [medium("Agent"), medium("Agent enemy")]

avgNumTurns = 0 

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
    players[0].firstHit = None
    players[0].lastHit = None
    players[0].queue = []
    players[0].orientation = [0,0]
    players[0].msg = None

    running = True 

    #game loop
    numTurns = -1
    while running:
        players[1], finished = players[0].update(players[1])
        running = not(finished)

        numTurns += 1 

    print(f"Game {e+1} - Turns = {numTurns}")
    avgNumTurns += numTurns

print(f"Average number of turns to win = {avgNumTurns/10000}")