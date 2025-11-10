import pygame, math, random, json

import pygame.gfxdraw
from dqnTraining.DeepReinforcementLearning import *
import matplotlib.pyplot as plt
import time 

pygame.mixer.pre_init(22050, -8, 1, 1)
pygame.init()
window = pygame.display.set_mode((800,800))
clock = pygame.time.Clock()
fps = 60
dt = 0
arial = pygame.font.SysFont("arial", 50)
btnText = pygame.font.SysFont("arial", 30)
chartText = pygame.font.SysFont("arial", 15)


soundEffects = {
    "click": pygame.mixer.Sound("music/click.mp3"),
    "hover": pygame.mixer.Sound("music/hover.mp3"),
    "miss": pygame.mixer.Sound("music/miss.mp3"),
    "hit": pygame.mixer.Sound("music/hit.mp3"),
    "sunk": pygame.mixer.Sound("music/sunk.mp3"),
    "win": pygame.mixer.Sound("music/victory.mp3"),
    "keypress": pygame.mixer.Sound("music/keypress.wav")
}

paused = False
timeElapsed = 0

mousePos = (0,0)
click = False
prevClick = False
prevMousePos = (0,0)

#load profiles from the text file storing the JSON string
file = open("profiles.txt", "r")
profiles = json.load(file)
file.close()
#stores the index of the profile currently selected
currentProfile = None
secondProfile = None 

colours = [(255,0,0), (255,127,0), (255,255,0), (0,255,0), (0,0,255), (75,0,130), (148,0,211), (255,255,255), (128,128,128), (0,0,0)]

defaultProfile = {
    "name": "Guest",
    "profileIcon": "guestIcon.png", 
    "windowColour":9, #black
    "firstColour":7, #white
    "secondColour":8, #grey
    "textColour":0, #red
    "shipColour":8, #grey
    "hitColour":3, #green
    "sinkColour":2, #yellow
    "missColour":0, #red
    "soundEffectsVol": 1,
    "gameMusicVol": 1 
}

computerIcon = pygame.image.load("profileIcons/computerIcon.png")

def colourValidation(key):
    if currentProfile == None:
        #there is no colour stored in the user is currently signed in as a guest, therefore the default colour should be used 
        return colours[defaultProfile[key]]
    else:
        #the user is currently signed in so use their colour  
        return colours[profiles[currentProfile][key]]

class button:
    def __init__(self, x, y, width, height, text=None):
        self.surface = pygame.Rect(x, y, width, height)
        self.text = text
        self.textColour = colourValidation("textColour")

        #store different colours to make the buttons interactive 
        self.inactiveColour = colourValidation("firstColour")
        self.activeColour = colourValidation("secondColour")

        self.firstHover = True
    
    def update(self):
        #if the mouse is hovering over the button, then change the colour to indicate this to the user 
        if self.surface.collidepoint(mousePos):
            #only play the sound effect the first time the button is hovered over
            if self.firstHover:
                pygame.mixer.Sound.play(soundEffects["hover"])
                self.firstHover = False

            pygame.draw.rect(window, self.activeColour, self.surface)
            

        else:
            #set the colour as 'inactive' when the mouse is not hovering over
            pygame.draw.rect(window, self.inactiveColour, self.surface)
            self.firstHover = True
        
        #There is text to be placed on the button 
        if self.text != None:
            #place the text at the center of the button 
            displayText(btnText, self.text, self.surface.center, self.textColour)

        if self.surface.collidepoint(mousePos) and click and prevClick == False:
            #if the button is pressed
            pygame.mixer.Sound.play(soundEffects["click"])
            time.sleep(0.2)
            return True
        else:
            return False
        
class textBox:
    def __init__(self, x, y, width, height, defaultValue=""):
        self.surface = pygame.Rect(x, y, width, height)

        #variables for flashing cursor
        self.cursor = pygame.Rect(0, 0, 2, self.surface.height*0.8)
        self.cursorPos = 0 
        self.cursorFlashTime = 0.5 
        self.timeElapsed = 0
        self.cursorVisible = True 

        self.colour = colourValidation("firstColour")
        self.textColour = colourValidation("textColour")
        #store the current contents of the text box 
        self.value = ""
        self.defaultValue = defaultValue
        #boolean variable representing whether the user is currently interacting with the text box 
        self.selected = False 

    def update(self, keyPressed):
        if self.surface.collidepoint(mousePos) and click and prevClick == False:
            #if the textBox has just been clicked, then update selected to true to indicate it is active and should be recording keypresses
            self.selected = True 
        elif self.surface.collidepoint(mousePos) == False and click and prevClick == False:
            #if the user has just clicked on an object other than the text box, then updated selected to false to indicate it is inactive
            self.selected = False

        if self.selected and keyPressed != None and keyPressed != " ":
            pygame.mixer.Sound.play(soundEffects["keypress"])
            time.sleep(0.1)
            #if the text box is currently active and a key has been pressed this frame, then update the value of the text box 
            #special keys use different commands 
            if keyPressed == "backspace":
                #remove last character from string 
                if self.cursorPos != 0:
                    self.value = self.value[:self.cursorPos-1] + self.value[self.cursorPos:]
                    self.cursorPos -= 1 
            elif keyPressed == "space":
                self.value = self.value[:self.cursorPos] + " " + self.value[self.cursorPos:]
                self.cursorPos += 1
            elif keyPressed == "enter":
                #the user has entered the string so deactivate text box 
                self.selected = False
                #reset variables required for flashing cursor 
                self.timeElapsed = 0
                self.cursorVisible = True 
            elif keyPressed == "left":
                #set lower boundary so cursor position cannot move any further than before the text 
                if self.cursorPos != 0:
                    self.cursorPos -= 1
            elif keyPressed == "right":
                #set upper boundary so cursor position cannot move any further after the text
                if self.cursorPos != len(self.value):
                    self.cursorPos += 1
            else:
                #if no special character, then just add the character onto the end of the string 
                self.value = self.value[:self.cursorPos] + keyPressed + self.value[self.cursorPos:]
                self.cursorPos += 1

        if self.selected:
            #increment the timer 
            self.timeElapsed += dt
            if self.timeElapsed >= self.cursorFlashTime:
                #if a time greater than self.cursorFlashTime (0.5s) has occurred since the last cursor update
                #then reverse the visibility of the cursor e.g. true -> false and reset the timer 
                self.timeElapsed = 0 
                self.cursorVisible = not(self.cursorVisible)

        #draw text box and contents to screen
        pygame.draw.rect(window, self.colour, self.surface)

        #draw the characters before the cursor to the screen

        #find the rectangle for the whole text and centre this in the text box 
        wholeTextRect = btnText.render(self.value, True, self.textColour).get_rect(center=self.surface.center)
        #use the top left coordinate of the wholeTextRect to create a rectangle for text before the cursor in the correct position 
        textRect = btnText.render(self.value[:self.cursorPos], True, self.textColour).get_rect(topleft=wholeTextRect.topleft)
        #use the rectangle for this to then draw the cursor to the screen
        self.cursor.centerx = textRect.right
        self.cursor.centery = self.surface.centery
        #draw the text to the screen after the cursor has been created
        if self.value == "" and self.selected == False:
            displayText(btnText, self.defaultValue, self.surface.center, self.textColour)
        else:
            displayText(btnText, self.value, self.surface.center, self.textColour)

        if self.selected and self.cursorVisible:
            #if the text box is active and the cursor should be visible, then draw the cursor
            pygame.draw.rect(window, (0,0,0), self.cursor)

class selector:
    def __init__(self, x, y, width, height):
        self.wholeRect = pygame.Rect(x, y, width, height)
        #create background surface 
        self.surface = pygame.Rect(x, y, height, height)
        self.surface.center = self.wholeRect.center
        self.colour = colourValidation("firstColour")

        #initialise buttons used for switching between icons. For now, use set coordinates 
        dim = (self.wholeRect.width - self.surface.width) / 4
        btn1X = self.surface.left - (dim * 3/2)
        btn2X = self.surface.right + (dim / 2)
        btnY = self.surface.centery - (dim / 2)
        self.btn1 = button(btn1X, btnY, dim, dim, "<")
        self.btn2 = button(btn2X, btnY, dim, dim, ">")

        #this will be store another object responsible for managing the content of the selector
        self.data = None
        #used to point to the current image being displayed
        self.currentItem = 0

    def update(self):
        if self.btn1.update():
            #move backwards by one image
            self.currentItem -= 1

            if self.currentItem < 0:
                #when the index moves outside list, loop back to through list 
                self.currentItem += self.data.length()

        if self.btn2.update():
            #move forwards by one image 
            self.currentItem += 1

            if self.currentItem > self.data.length()-1:
                #when the index moves outside list, loop back to through list 
                self.currentItem -= self.data.length()

        #draw background surface to the screen 
        pygame.draw.rect(window, self.colour, self.surface)
        #draw selected item to screen 
        self.data.update(self.currentItem)

class imgSelector:
    def __init__(self, selectorSurface, images):
        #store all the images in a list (convert from dictionary they are currently stored in) and scale them so they fit correctly
        self.images = []
        for key in images:
            self.images.append(pygame.transform.scale(images[key], (selectorSurface.height*0.85, selectorSurface.height*0.85)))

        #this is used to place images at the centre of the background surface
        self.imgRect = self.images[0].get_rect(center=selectorSurface.center)

    def length(self):
        #return length of data 
        return len(self.images)

    def update(self, currentImage):
        #draw the current image selected to the screen
        window.blit(self.images[currentImage], self.imgRect)

class colourSelector:
    def __init__(self, selectorSurface, colours):
        #define the surface used to display all colours and position correctly
        self.surface = pygame.Rect(0, 0, selectorSurface.width*0.85, selectorSurface.height*0.85)
        self.surface.center = selectorSurface.center

        #store the list of colours to be cycled through
        self.colours = colours

    def length(self):
        #return the length of the data 
        return len(self.colours)

    def update(self, currentColour):
        #draw the current colour selected to the screen 
        pygame.draw.rect(window, self.colours[currentColour], self.surface)


class textMessage:
    def __init__(self, centerX, centerY, text, popUpTime=None, font=btnText, backgroundRect=None):
        #store background rect and using coordinates provided position it correctly
        self.backgroundRect = backgroundRect
        self.backgroundColour = colourValidation("firstColour")
        if backgroundRect != None:  
            self.backgroundRect.center = (centerX, centerY)

        #center position of text
        self.centerX = centerX
        self.centerY = centerY
        
        #text properties 
        self.text = text 
        self.textColour = colourValidation("textColour")
        self.font = font

        #variables to control whether the message should be visible or not
        #pop messages use a timer to do this
        self.popUpTime = popUpTime
        self.timeElapsed = 0
        
        if popUpTime != None: 
            self.visible = False
        else:
            self.visible = True 

    def update(self):
        if self.backgroundRect != None:
            pygame.draw.rect(window, self.backgroundColour, self.backgroundRect)

        if self.popUpTime != None and self.visible:
            #this is a pop up message and is currently visible so should be timing
            #incremeent timeElapsed to store how long the text has been visible 
            self.timeElapsed += dt 
            if self.timeElapsed >= self.popUpTime:
                #once the text has been visible for the specificied time, then reset timeElapsed and stop displaying the text
                self.timeElapsed = 0
                self.visible = False 

        if self.visible:
            #if the text is visible, then display to the screen
            displayText(self.font, self.text, (self.centerX, self.centerY), self.textColour)

    def show(self):
        self.visible = True 
        #this makes sure that the timer is reset if the text was already visible
        self.timeElapsed = 0

def switchPlayer(players, currentPlayer):
    #switches between the players in the list
    if players[currentPlayer] == players[0]:
        currentPlayer = 1
    else:
        currentPlayer = 0
    return currentPlayer

def checkDuplicate(data):
    for item1 in data:
        found = False
        for item2 in data:
            if item1 == item2 and not found:
                found = True
            elif item1 == item2 and found:
                return True
    return False

def displayText(font, text, centerPos, colour):
    text = font.render(text, True, colour)
    textRect = text.get_rect(center=centerPos)
    window.blit(text, textRect)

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
    def __init__(self, id, length, startPos):
        self.id = id
        self.length = length
        self.startPos = startPos
        self.colour = colourValidation("shipColour")
        self.dimensions = 50
        self.surface = pygame.Rect(startPos[0], startPos[1], self.dimensions, self.dimensions*length)
        self.selected = False
        self.placed = False
        self.updatePoints()

    def updatePoints(self):
        self.points = []
        for x in range(self.length):
            if self.surface.height > self.surface.width:
                #orientated vertically
                self.points.append((self.surface.x, self.surface.y+(x*self.dimensions)))
            else:
                #orientated horizontally
                self.points.append((self.surface.x+(x*self.dimensions), self.surface.y))

    def checkSelected(self, shipSelected):
        if self.surface.collidepoint(mousePos[0], mousePos[1]) and click:
            if shipSelected == None:
                shipSelected = self.id
            
        self.selected = shipSelected == self.id
        return shipSelected
    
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
    
    def resetPos(self):
        if self.surface.width > self.surface.height:
            self.rotate()
        self.surface.topleft = self.startPos
        
    def rotate(self):
        #swap width and height
        width = self.surface.width
        self.surface.width = self.surface.height
        self.surface.height = width

    def update(self):
        #draw rectangle to screen
        pygame.draw.rect(window, self.colour, self.surface)

        
class gameBoard():
    def __init__(self, offsetX, offsetY, boardDim):
        cellDim = boardDim / 10

        #store to be used when placing ships on screen
        self.offsetX = offsetX
        self.offsetY = offsetY

        self.board = [[cell(x ,y, cellDim, offsetX, offsetY) for x in range(10)] for y in range(10)]
        self.surface = pygame.Rect(offsetX, offsetY, boardDim, boardDim)

        self.hitColour = colourValidation("hitColour")
        self.missColour = colourValidation("missColour")
        self.sinkColour = colourValidation("sinkColour")

    def closestCell(self, coord):
        #find the closest cell to a coordinate

        #set the initial closest cell to (0, 0) - needs a default value to cause no error
        closeCellPos = (0,0)
        for y in range(10):
            for x in range(10):
                #loop through each cell in the board
                #calculate the distance between the centre of the cell and the coordinate of the ship 
                self.board[y][x].findDistance(coord)

                #if the cell has a smaller distance than the currently stored closest cell
                if self.board[y][x].distance < self.board[closeCellPos[1]][closeCellPos[0]].distance:
                    #update closest cell
                    closeCellPos = (x, y)
        #continue looping until found the distance from each cell to then have found the closest cell
        
        #return the top left coordinates of the closest cell
        return closeCellPos
    
    def showHits(self):
        for row in self.board:
            for cell in row:
                if cell.value == "hit":
                    colour = self.hitColour
                elif cell.value == "miss":
                    colour = self.missColour
                elif cell.value == "sunk":
                    colour = self.sinkColour
                else:
                    colour = cell.colour
                    
                pygame.draw.rect(window, colour, cell.surface)
    
    def selectedCell(self, coord):
        for y in range(10):
            for x in range(10):
                if self.board[y][x].surface.collidepoint(coord):
                    return (x,y)
        return None
    
    def changeCellColour(self, colour, points):
        #change particular cell colours 
        for coord in points:
            self.board[coord[1]][coord[0]].colour = colour

    def changeBoardColour(self, colour):
        #reset the entire board colour 
        for y in range(10):
            for x in range(10):
                self.board[y][x].colour = colour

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

                
    def update(self):
        #draw cells to screen
        for row in self.board:
            for obj in row:
                obj.update()

class cell:
    def __init__(self, x, y, cellDim, offsetX, offsetY):
        self.surface = pygame.Rect(x*cellDim + offsetX, y*cellDim + offsetY, cellDim, cellDim)
        self.colour = colourValidation("firstColour")
        self.value = None
        self.hit = False

    def update(self):
        #draw cell to screen
        pygame.draw.rect(window, self.colour, self.surface)

    def findDistance(self, coord):
        #calclate distance between coordinate and top left of cell using pythagoras
        self.distance = math.sqrt((coord[0]-self.surface.x)**2 + (coord[1]-self.surface.y)**2)

class player:
    def __init__(self, id):
        self.ships = [ship("5", 5, (675,25)), 
                      ship("4", 4, (675, 300)),
                      ship("3a", 3, (75, 100)),
                      ship("3b", 3, (75, 275)),
                      ship("2", 2, (75, 450))]
        self.board = gameBoard(150, 25, 500)
        self.placingShips = True
        self.takingGo = False
        self.choosingSpot = True
        self.msg = None
        self.displayMsg = ""
        self.firstTimePause = True

        self.id = id 

        self.textColour = colourValidation("textColour")

    def update(self, enemy):
        if self.placingShips:
            finished = self.placeShips()

            self.placingShips = not(finished)
            self.takingGo = finished
        
        elif self.takingGo:
            if self.choosingSpot:
                self.chooseSpot()
                finished = False
            else:
                enemy, finished, won = self.displayTurn(enemy)
                if won:
                    return enemy, "won"
            
        else:
            finished = False

        return enemy, finished

    def displayTurn(self, enemy):
        global paused, timeElapsed
        finished = False
        
        if not(paused):
            #find the relevant ship and remove the point from the ship 
            for ship in enemy.ships:
                result = ship.checkHit(self.cell)
                if result == "hit":
                    self.msg = "Hit"
                    self.board.board[self.cell[1]][self.cell[0]].value = "hit"
                    break
                elif result == "sunk":
                    self.sunkShip = ship
                    self.board.changeCellContents(ship.origPoints, "sunk")
                    enemy.ships.remove(ship)
                    self.msg = "Sunk"
                    break
                        
            if result == None:
                #the selected cell has missed all enemy ships 
                self.msg = "Miss"
                self.board.board[self.cell[1]][self.cell[0]].value = "miss"

            paused = True
            self.board.board[self.cell[1]][self.cell[0]].hit = True

        else:
            if self.firstTimePause:
                if self.msg == "Miss":
                    pygame.mixer.Sound.play(soundEffects["miss"])
                elif self.msg == "Hit":
                    pygame.mixer.Sound.play(soundEffects["hit"])
                elif self.msg == "Sunk":
                    pygame.mixer.Sound.play(soundEffects["sunk"])
                self.firstTimePause = False 

            #create a pause of 2 seconds 
            self.displayMsg = self.msg
            timeElapsed += dt
            if timeElapsed > 2:
                paused = False 
                timeElapsed = 0 
                finished = True
                self.choosingSpot = True
                self.displayMsg = ""
                self.firstTimePause = True 

                if self.__class__ == human:
                    #if the player is a human, then update statistics
                    #increment number of turns 
                    self.numTurns += 1

                    #decide whether the last coordinatate was a hit, sink or miss and increment the correct attribute 
                    if self.msg == "Hit":
                        self.numHits += 1
                    elif self.msg == "Sunk":
                        self.numSinks += 1
                        self.numHits += 1
                    else:
                        self.numMiss += 1 

        self.board.showHits()
        return enemy, finished, len(enemy.ships) == 0 and not(paused)



class human(player):
    def __init__(self, id, profileIndex):
        player.__init__(self, id)
        self.shipSelected = None
        self.firstTime = True

        #data collected throughout the game for the statistics page
        self.numTurns = 0
        self.numHits = 0 
        self.numSinks = 0
        self.numMiss = 0 

        self.boardColour = colourValidation("firstColour")
        self.hoverColour = colourValidation("secondColour")

        self.readyButton = button(550,550, 225, 225, "READY")


        #store the profile icon and username. This depends on whether the user is signed in or not
        #the values should either be collected from default profile or profiles
        if profileIndex == None:
            name = defaultProfile["name"]
            profileIcon = defaultProfile["profileIcon"]
        else:
            name = profiles[profileIndex]["name"]
            profileIcon = profiles[profileIndex]["profileIcon"]

        self.username = textMessage(275, 662.5, name)
        self.profileIcon = pygame.image.load(f"profileIcons/{profileIcon}").convert_alpha()
        
    def placeShips(self):
        self.board.changeBoardColour(self.boardColour)
        for index in range(len(self.ships)):
            self.shipSelected = self.ships[index].checkSelected(self.shipSelected)
    
            if self.ships[index].selected and click:
                #if the ship is currently being hovered over and clicked
                if self.ships[index].placed:
                    #if the ship has already been placed, then change cell values back to None
                    self.board.changeCellContents(self.ships[index].points, None)

                    #decide which bubble coordinates to remove from the board and check for no overlaps
                    allBubbleCoords = []
                    for ship in self.ships:
                        if ship != self.ships[index]:
                            allBubbleCoords += generateBubbleCoords(ship.points)

                    for coord in generateBubbleCoords(self.ships[index].points):
                        if coord not in allBubbleCoords:
                            self.board.changeCellContents([coord], None)
                    self.ships[index].placed = False
    
                #ship is currently selected and being moved
                self.ships[index].surface.x += mousePos[0] - prevMousePos[0]
                self.ships[index].surface.y += mousePos[1] - prevMousePos[1]
                self.ships[index].updatePoints()
                coords = [self.board.closestCell(point) for point in self.ships[index].points]
    
                if checkDuplicate(coords) or self.board.cellsContain(coords):
                    #position invalid
                    self.board.changeCellColour((255,0,0), coords)
                else:
                    #position valid
                    self.board.changeCellColour((0,255,0), coords)
    
            elif self.ships[index].selected and click == False:
                #ship was being moved but has now been released - needs to be placed
                coords = [self.board.closestCell(point) for point in self.ships[index].points]
    
                #check for duplicates or if cells already contain another ship
                if checkDuplicate(coords) or self.board.cellsContain(coords):
                    #there is a duplicate, reset position
                    self.ships[index].resetPos()
                
                else:
                    pygame.mixer.Sound.play(soundEffects["hover"])

                    #place ship (self.points now is used to store the cell coordinates)
                    self.ships[index].points = []
                    self.ships[index].origPoints = []
                    for coord in coords:
                        self.ships[index].points.append(coord)
                        self.ships[index].origPoints.append(coord)
    
                    #place ship in new position, add offset from board so ships are placed on board and not if board was in top left
                    self.ships[index].surface.topleft = (coords[0][0]*self.ships[index].dimensions +self.board.offsetX, coords[0][1]*self.ships[index].dimensions +self.board.offsetY)
                    self.board.changeCellContents(coords + generateBubbleCoords(self.ships[index].points), self.ships[index].id)
    
                    #change boolean values
                    self.ships[index].placed = True
                    self.ships[index].selected = False
                self.shipSelected = None
    
        #draw the ships and board to the screen
        self.board.update()
        for ship in self.ships:
            ship.update()
    
        if self.readyButton.update():
            #if the button is clicked
            for ship in self.ships:
                if ship.placed == False:
                    return False
            return True
        return False
        #if the button has been pressed and all ships have been placed, then return player, True
        #else return player, False 

    def chooseSpot(self):
        self.board.changeBoardColour(self.boardColour)
        #find the cell the user is currently hovering over
        self.cell = self.board.selectedCell(mousePos)
        
        if self.cell != None:
            #the mouse is hovering over a cell
            self.board.changeCellColour(self.hoverColour, [self.cell])

            if click:
                self.choosingSpot = self.board.board[self.cell[1]][self.cell[0]].hit

        self.board.showHits()
   

class computer(player):
    def __init__(self, id):
        player.__init__(self, id)

        self.profileIcon = computerIcon 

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
    
            #place ship in new position 
            if shipPos[0][1] == shipPos[1][1]:
                #the ship should be placed horizontally, rotate
                self.ships[index].rotate()
            self.ships[index].surface.topleft = (shipPos[0][0]*self.ships[index].dimensions, shipPos[0][1]*self.ships[index].dimensions)
            
        return True

class easy(computer):
    def __init__(self, id):
        #call init method for player superclass so that class is instantiated correctly
        computer.__init__(self, id)
        #create a list of every possible coordinate on the game board to select using for loops 
        self.movesAvailable = [(x,y) for x in range(10) for y in range(10)]

        self.username =  textMessage(275, 662.5, "Computer - Easy")
        
    def chooseSpot(self):
        #pick a random spot the the movesAvailable list and store this under self.cell
        #self.cell represents the chosen cell selected by the player that turn 
        self.cell = self.movesAvailable[random.randint(0, len(self.movesAvailable)-1)]
        #remove the cell coordinate selected from self.movesAvailable - this move is no longer available and is now illegal
        self.movesAvailable.remove(self.cell)
        #set self.choosingSpot to false to indicate to algorithm has selected a spot 
        #displayTurn() method should now be called
        #This is used for comptability with the human class so they can have the same superclass - player 
        self.choosingSpot = False

class medium(computer):
    def __init__(self, id):
        computer.__init__(self, id)
        
        self.movesAvailable = [(x,y) for x in range(10) for y in range(10)]
        self.firstHit = None
        self.lastHit = None
        self.queue = []
        self.orientation = [0,0]

        self.username =  textMessage(275, 662.5, "Computer - Medium")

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

class hard(computer):
    def __init__(self, id):
        computer.__init__(self, id)

        self.agent = dqnAgent(model=neuralNetwork(), targetModel=neuralNetwork())
        self.agent.model.load("architectureBattleshipsTest2Repeat/architecture.txt")
        self.agent.epsilon = 0

        self.boardData = np.zeros((10, 10, 3), dtype="float32")

        self.movesAvailable = [(x,y) for x in range(10) for y in range(10)]
        self.firstTime = True 

        self.username =  textMessage(275, 662.5, "Computer - Hard")

    def updateBoardDataAndReward(self):
        #update board by setting new hits, misses and sinks to 1 on the correct depth of board
        if self.msg == "Miss":
            #miss, change on depth 0 
            self.boardData[self.cell[0], self.cell[1], 0] = 1
            self.reward = 1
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

    def chooseSpot(self):
        if not self.firstTime:
            self.updateBoardDataAndReward()
        self.firstTime = False

        #pass state to policy network to decide action to take
        self.action = self.agent.pickAction(np.array([self.boardData]))

        #convert single number between 0 and 99 into a coordinate (x, y)
        x = self.action % 10 
        y = self.action // 10

        #assign this coordinate to self.cell
        #this is the coordinate the computer has decided to hit
        self.cell = (x, y)

        if self.cell not in self.movesAvailable:
            self.cell = self.movesAvailable[random.randint(0, len(self.movesAvailable)-1)]

        #set self.choosingSpot to false to indicate to algorithm has selected a spot 
        #displayTurn() method should now be called
        #This is used for comptability with the human class so they can have the same superclass - player 
        self.choosingSpot = False

        #remove cells that have been selected so that the computer does not select illegal moves 
        self.movesAvailable.remove(self.cell)

#TODO
#- Train hard ai using code already created
#- Implement trained hard ai within main.py
#- Create main menu 
#- Create accounts (saving and loading accounts)
#- Create statistics page

def gameWindow(players):
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt

    #player 1 will start
    currentPlayer = 0
    
    windowColour = colourValidation("windowColour")

    backButton = button(50, 25, 50, 50, "<")

    displayMsg = textMessage(662.5, 662.5, "", backgroundRect=pygame.Rect(0, 0, 225, 225))

    #pygame loop 
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)       

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    #if the r key is pressed, and the player is placing ships, then the ship should be rotated
                    if players[currentPlayer].placingShips:
                        for obj in players[currentPlayer].ships:
                            #find which ship is currently selected by looping through all ships
                            if obj.selected:
                                #rotate the ship 
                                obj.rotate() 
                                #set centre of rectangle to mouse position and update 
                                obj.surface.center = mousePos
                                obj.updatePoints()

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status 
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        #find the opposite index e.g. if current player is 0 then not current player is 1
        notCurrentPlayer = switchPlayer(players, currentPlayer)
        #update the current player allowing the user to take their turn, passing through the enemy
        players[notCurrentPlayer], finished = players[currentPlayer].update(players[notCurrentPlayer])

        if players[currentPlayer].placingShips == False:
            #check whether ships are being updated before updating the text and displaying
            displayMsg.text = players[currentPlayer].displayMsg
            displayMsg.update()

        #display user details
        players[currentPlayer].username.update()
        window.blit(players[currentPlayer].profileIcon, (50, 612.5))
        
        if finished == True:
            #if the player has finished this stage e.g. taken a guess at where to hit, then switch current player
            currentPlayer = switchPlayer(players, currentPlayer)

        elif finished == "won":
            #if the game is over and someone has one, return the next window to be opened (in this case winWindow)
            #pass through the id of who won so the win window can display this to the user

            #before switching to winWindow, save the statistics of the game to the active profile
            for index in range(len(players)):
                #loop through first and second player updating statistics
                profileSelect = (currentProfile, secondProfile)[index]
                user = players[index]

                if user.__class__ == human and profileSelect != None:
                    #if this player was a human, then update the statistics of the account
                        #increment games played 
                    profiles[profileSelect]["gamesPlayed"] += 1 

                    if user == players[currentPlayer]:
                        #if the current player being updated was the winner, then increment games won 
                        profiles[profileSelect]["gamesWon"] += 1
                        #store data for graph
                        profiles[profileSelect]["numTurnsWin"].append((profiles[profileSelect]["gamesWon"], user.numTurns))
                    else:
                        #if the current player being updated lost, then increment games lost
                        profiles[profileSelect]["gamesLost"] += 1
                        #store data for graph 
                        profiles[profileSelect]["numTurnsLost"].append((profiles[profileSelect]["gamesLost"], user.numTurns))

                    #using attributes from the user classs, update number of turns, misses, hits and sinks 
                    profiles[profileSelect]["numTurns"] += user.numTurns
                    profiles[profileSelect]["numMiss"] += user.numMiss
                    profiles[profileSelect]["numHits"] += user.numHits
                    profiles[profileSelect]["numSinks"] += user.numSinks

                    if profiles[profileSelect]["quickestGame"] != None:
                        #compare this game with the current quickest game 
                        if user.numTurns < profiles[profileSelect]["quickestGame"]:
                            #if this game was shorter, then update value
                            profiles[profileSelect]["quickestGame"] = user.numTurns
                    else:
                        #there is currently not an entry for quickest game so this game is automatically the quickest 
                        profiles[profileSelect]["quickestGame"] = user.numTurns

                    if profiles[profileSelect]["slowestGame"] != None:
                        #compare this game with the current slowest game
                        if user.numTurns > profiles[profileSelect]["slowestGame"]:
                            #if this game was longer, then update value
                            profiles[profileSelect]["slowestGame"] = user.numTurns
                    else:
                        #there is currently not an entry for quickest game so this game is automatically the longest
                        profiles[profileSelect]["slowestGame"] = user.numTurns
                            
            return (winWindow, True, (players[currentPlayer].username.text, players[currentPlayer].profileIcon))

        if backButton.update():
            return (menuWindow, True, None)
    
        #store the previous click and mouse position. These are used for the next frame with buttons and placing ships exc
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

def winWindow(winnerDetails):
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt

    #create an instance of the button class to act as a button to return to the menu 
    homeButton = button(50, 50, 50, 50, "<")

    windowColour = colourValidation("windowColour")

    name = textMessage(400, 300, f"{winnerDetails[0]} has won")
    profileIcon = winnerDetails[1]

    pygame.mixer.Sound.play(soundEffects["win"])

    #pygame loop 
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        #if the home button is pressed, then return to the menu 
        if homeButton.update():
            #store the previous click and mouse position. These are used for the next frame with buttons and placing ships exc
            prevClick = click
            prevMousePos = mousePos

            return (menuWindow, True, None)

        #display winner 
        window.blit(profileIcon, (350, 150))
        name.update()
        
        #store the previous click and mouse position. These are used for the next frame with buttons
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

def selectDifficultyWindow():
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt

    #buttons for selecting different options 
    humanVShumanButton = button(250, 300, 300, 50, "Human vs Human")
    humanVSeasyButton = button(250, 400, 300, 50, "Human vs Easy AI")
    humanVSmediumButton = button(250, 500, 300, 50, "Human vs Medium AI")
    humanVShardButton = button(250, 600, 300, 50, "Human vs Hard AI")
    backButton = button(50, 50, 50, 50, "<")

    windowColour = colourValidation("windowColour")

    #pygame loop
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status 
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        #when a different button is pressed, passs through a differnt type of players depending on the button press
        if humanVShumanButton.update():
            #if it is a human vs human game, then first the second profile must be selected 
            return (selectProfile, True, True)
        if humanVSeasyButton.update():
            return (gameWindow, True, [human("Player 1", currentProfile), easy("Player 2")])
        if humanVSmediumButton.update():
            return (gameWindow, True, [human("Player 1", currentProfile), medium("Player 2")])
        if humanVShardButton.update():
            return (gameWindow, True, [human("Player 1", currentProfile), hard("Player 2")])

        if backButton.update():
            #when the back button is pressed, return to the menu
            return (menuWindow, True, None)

        #store the previous click and mouse position. These are used for the next frame with buttons
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

def menuWindow():
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt

    #create an instance of the button class to act as a button to start the game
    gameButton = button(250, 300, 300, 50, "Play")
    profileButton = button(250, 400, 300, 50, "Profile")
    statisticsButton = button(250, 500, 300, 50, "Statistics")
    settingsButton = button(250, 600, 300, 50, "Settings")

    errorMsg = textMessage(400, 200, "", 5)

    windowColour = colourValidation("windowColour")

    #pygame loop
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status 
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        #if the game button is pressed, then start the game
        if gameButton.update():
            return (selectDifficultyWindow, True, None)
        if profileButton.update():
            return (profileViewWindow, True, None)
        if statisticsButton.update():
            if currentProfile == None:
                #the user is still signed in as a guest, the statistics window should not be opened
                errorMsg.text = "CURRENTLY SIGNED IN AS A GUEST. NO STATISTICS SAVED"
                errorMsg.show() 
            else:
                return (statisticsWindow, True, None)
        if settingsButton.update():
            if currentProfile == None:
                #the user is still signed in as a guest, the settings window should not be opened
                errorMsg.text = "CURRENTLY SIGNED IN AS A GUEST. CANNOT CHANGE SETTINGS"
                errorMsg.show()
            else:
                return (settingsWindow, True, None)

        errorMsg.update()

        #store the previous click and mouse position. These are used for the next frame with buttons
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

def createAccountWindow(edit):
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt, currentProfile

    #initialise all elements on the screen
    username = textBox(175, 200, 450, 50, "ENTER USERNAME")

    profileSelector = selector(200, 325, 400, 200)
    profileSelector.data = imgSelector(profileSelector.surface, profileImages)

    cancelButton = button(100, 600, 250, 50, "CANCEL")
    #change text of create button depending on whether the account is being edited or created
    if edit:
        createButton = button(450, 600, 250, 50, "EDIT ACCOUNT")

        #if editing then load the current username and profile icon into the input elements from the profiles dictionary 
        username.value = profiles[currentProfile]["name"]
        #I find the index position of the current image by creating a list of the keys (filenames) of the profileImages dictionary 
        #the .index() function can be used to return the index of the specific filename required
        profileSelector.currentItem = list(profileImages).index(profiles[currentProfile]["profileIcon"])
    else:
        createButton = button(450, 600, 250, 50, "CREATE ACCOUNT")
    invalidMessage = textMessage(400, 700, "", 1.5)

    windowColour = colourValidation("windowColour")

    #pygame loop 
    while True:
        #set keyPressed to None at the beginning of every game loop so that the program does not think a key is constantly pressed
        keyPressed = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)
            
            elif event.type == pygame.KEYDOWN:
                #I use if statements to store keypresses 
                if event.key == pygame.K_BACKSPACE:
                    keyPressed = "backspace"
                elif event.key == pygame.K_RETURN: 
                    keyPressed = "enter"
                elif event.key == pygame.K_SPACE:
                    keyPressed = "space"
                elif event.key == pygame.K_LEFT:
                    keyPressed = "left"
                elif event.key == pygame.K_RIGHT:
                    keyPressed = "right"
                else:
                    #converts the event number of the key pressed into the actual character pressed  
                    keyPressed = event.unicode

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status 
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        #update all elements 
        username.update(keyPressed)
        profileSelector.update()
        if createButton.update():
            #if the create button is pressed
            #check whether the user has entered a username (presence check)
            if username.value == "":
                #invalid so show error message 
                invalidMessage.text = "NO USERNAME ENTERED" 
                invalidMessage.show()

            elif len(username.value) > 20:
                #maximum 20 characters
                #invalid so show error message 
                invalidMessage.text = "USERNAME TOO LONG. MAX LENGTH = 20 CHARS"
                invalidMessage.show()

            else:
                #valid
                if edit:
                    #update current profile 
                    #current profile index does not need to be updated as no new profile added to list
                    profiles[currentProfile]["name"] = username.value
                    profiles[currentProfile]["profileIcon"] = f"icon{profileSelector.currentItem + 1}.png"
                else:
                    #add the profile to profiles list. The profile icon can be determined using current index pos and adding 1
                    #statistics settings are added to the profile here as they are not stored for guests
                    profiles.append({
                        "gamesPlayed": 0, 
                        "gamesWon": 0, 
                        "gamesLost": 0, 
                        "numTurns": 0, 
                        "numMiss": 0, 
                        "numHits": 0, 
                        "numSinks": 0,
                        "quickestGame": None,
                        "slowestGame": None, 
                        "numTurnsWin": [], 
                        "numTurnsLost": [], 
                    })
                    #update the current profile to be the one currently selected
                    currentProfile = len(profiles) - 1
                    #add the default settings to the profile dictionary
                    profiles[currentProfile].update(defaultProfile)
                    #add any other settings which are originally stored by the default profile 
                    profiles[currentProfile]["name"] = username.value 
                    profiles[currentProfile]["profileIcon"] = f"icon{profileSelector.currentItem + 1}.png" 

                #return to profileViewWindow after updating
                return (profileViewWindow, True, None)


        if cancelButton.update():
            #if the cancel button is pressed then return
            return (profileViewWindow, True, None)

        invalidMessage.update()

        #store the previous click and mouse position. These are used for the next frame with buttons
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

def profileViewWindow():
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt, currentProfile

    if currentProfile != None:
        #define a rectangle to be the border the profile icon 
        borderDim = 300
        border = pygame.Rect(50, 100, borderDim, borderDim)
        #load the profile icon filename from the profiles dictionary 
        filename = profiles[currentProfile]["profileIcon"]
        #load the profile icon and resize to be 85% of height/width of border 
        profileIcon = pygame.transform.scale(profileImages[filename], (borderDim * 0.85, borderDim * 0.85))
        #get a rectangle of the profile icon to then set the centre to the centre of the border 
        #this rectangle will be passed to the blit function to describe where the image should be placed on the screen
        imgRect = profileIcon.get_rect()
        imgRect.center = border.center

        #initialise all elements to be displayed on screen
        username = textMessage(200, 450, f"USERNAME: {profiles[currentProfile]['name']}")

    viewStatistics = button(50, 500, 300, 50, "VIEW STATISTICS")
    changeProfile = button(450, 50, 300, 50, "CHANGE PROFILE")
    createProfile = button(450, 150, 300, 50, "CREATE PROFILE")
    editProfile = button(450, 250, 300, 50, "EDIT PROFILE")
    deleteProfile = button(450, 350, 300, 50, "DELETE PROFILE")

    text = textMessage(400, 400, "CURRENTLY SIGNED IN AS GUEST")

    backButton = button(50, 25, 50, 50, "<")

    windowColour = colourValidation("windowColour")
    firstColour = colourValidation("firstColour")

    #pygame loop 
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status 
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        if currentProfile == None:
            #no profile is selected
            text.update()
        else:
            #profile is selected
            #draw profile icon and border 
            pygame.draw.rect(window, firstColour, border)
            window.blit(profileIcon, imgRect)

            #these are elements that are only displayed when a profile is selected
            username.update()
            if viewStatistics.update():
                #go to statistics window to view statistics 
                return (statisticsWindow, True, None)
            if deleteProfile.update():
                #if the delete button is pressed then delete the current profile from the profiles list
                profiles.remove(profiles[currentProfile])
                #set current profile to none (guest)
                currentProfile = None 
            if editProfile.update():
                #pass parameter as True to indicate to edit current profile
                return (createAccountWindow, True, True)

        #update elements that are displayed no matter whether a profile is selected
        if changeProfile.update():
            #go to selectProfile 
            return (selectProfile, True, None)
        if createProfile.update():
            #pass parameter as False to indicate to create a new profile 
            return (createAccountWindow, True, False)
        
        if backButton.update():
            return (menuWindow, True, None)

        #store the previous click and mouse position. These are used for the next frame with buttons
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

class profile:
    def __init__(self, width, height, profileIndex, numProfilePerPage=5, secondProfile=False):
        #create a rect used as a reference to define the positions of the elements contained within it 
        self.contentsRect = pygame.Rect(0, 0, width, height)

        #create elements required for each profile. For now, I have hardcoded some x coordinates and dimensions for during testing
        #this will be changed later
        self.username = textMessage(50, 0, profiles[profileIndex]["name"])
        self.profileIcon = profileImages[profiles[profileIndex]["profileIcon"]]
        self.profileRect = self.profileIcon.get_rect()
        self.profileRect.x = 250
        self.selectButton = button(600, 0, 100, 40, "SELECT")

        #store for when select button is pressed to change value of current profile 
        self.profileIndex = profileIndex

        if secondProfile:
            profileIndex -= 1

        #calculate the current page number (first page is 0)
        self.pageNum = profileIndex // numProfilePerPage
        #calculate the current location of the profile on the page (first on the page is 0)
        self.pageLocation = profileIndex % numProfilePerPage

    def display(self, pageNum):
        #I need to access currentProfile in order to change it 
        global currentProfile
        if pageNum == self.pageNum:
            #if the user is currently on the page when this profile should be displayed
            #update the y coordinate of the contents rect so that the new y position is the bottom of the profile above it 
            self.contentsRect.y = self.contentsRect.height * self.pageLocation
            #update all the elements using the contents rect y position 
            self.username.centerY = self.contentsRect.centery
            self.profileRect.centery = self.contentsRect.centery
            self.selectButton.surface.centery = self.contentsRect.centery

            #display all elements to the screen
            self.username.update()
            window.blit(self.profileIcon, self.profileRect)
            if self.selectButton.update():
                #when the select button is pressed update current profile to the one selected
                #return true to indicate it has been pressed
                return True
            
        return False

def selectProfile(secondPlayer=False):
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt, currentProfile, secondProfile

    if secondPlayer and currentProfile != None:
        #remove the first player from the profile list temporarily 
        #temp = profiles[currentProfile]
        #profiles.remove(temp)
        #profilesList = [profile(800, 100, index) for index in range(len(profiles))]
        #add the current profile back into the list after
        #profiles.append(temp)
        #the current profile has been moved to the back of the list so the index should be updated
        #currentProfile = len(profiles)-1

        tempProfiles = profiles.copy()
        tempProfiles.remove(tempProfiles[currentProfile])
        
        profilesList = []
        for index in range(len(tempProfiles)):
            if index >= currentProfile:
                profilesList.append(profile(800, 100, index+1, secondProfile=True))
            else:
                profilesList.append(profile(800, 100, index))
    else:
        profilesList = [profile(800, 100, index) for index in range(len(profiles))]

    #start off by displaying the first page of the list 
    pageNum = 0
    #find the maximum page number by finding the calculated page number of the final profile in the list
    maxPageNum = profilesList[-1].pageNum
    #initialise buttons used for list navigation
    nextButton = button(600, 700, 50, 50, ">")
    backButton = button(150, 700, 50, 50, "<")
    #initialise text message for displaying page number
    pageText = textMessage(400, 700, f"PAGE {pageNum+1}/{maxPageNum+1}")

    guestButton = button(250, 600, 300, 50, "GUEST")

    windowColour = colourValidation("windowColour")

    #pygame loop 
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status 
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        for element in profilesList:
            #loop through each profile and display if necessary
            if element.display(pageNum):
                #a select button has been pressed and currentProfile has been updated
                if secondPlayer:
                    secondProfile = element.profileIndex

                    return (gameWindow, True, [human("Player 1", currentProfile), human("Player 2", secondProfile)])
                else:
                    currentProfile = element.profileIndex
                    #return to profileViewWindow
                
                    #update volume before returning 
                    updateVolume(profiles[currentProfile]["gameMusicVol"], profiles[currentProfile]["soundEffectsVol"])

                    return (profileViewWindow, True, None)

        if nextButton.update() and pageNum != maxPageNum:
            #if not on last page and next button pressed, move onto next page by incrementing pageNum by one 
            pageNum += 1
            pageText.text = f"PAGE {pageNum+1}/{maxPageNum+1}"
        if backButton.update() and pageNum != 0:
            #if not on first page and back button pressed, move onto page before by decreasing pageNum by one
            pageNum -= 1
            pageText.text = f"PAGE {pageNum+1}/{maxPageNum+1}"

        if guestButton.update():
            #if the guest button is pressed, then sign the user in as a guest by setting the current profile to None 
            if secondPlayer:
                secondProfile = None 
                return (gameWindow, True, [human("Player 1", currentProfile), human("Player 2", secondProfile)])
            
            else:
                currentProfile = None 
                return (profileViewWindow, True, None)

        pageText.update()

        #store the previous click and mouse position. These are used for the next frame with buttons
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

class chart:
    def __init__(self, x, y, height, width, points, yRange, lineColours, xLabel, yLabel, numLabel=6, chartSize=0.8, pointRadius=3):
        #store the background of the chart as a rectangle
        self.background = pygame.Rect(x, y, width, height)
        #store the chart as a rectangle with a reduced size compared to the background rectangle
        self.chart = pygame.Rect(0, 0, width * chartSize, height * chartSize)
        #place the chart in the centre of the background background
        self.chart.center = self.background.center

        #update points 
        self.points = points
        self.lineColours = lineColours
        self.pointRadius = pointRadius

        self.textColour = colourValidation("textColour")
        self.firstColour = colourValidation("firstColour")
        
        #render the text for the xlabel and store it. This does not need to be rendered every frame as it will not be changed 
        self.xLabel = chartText.render(xLabel, True, self.textColour)
        #get rectangle from text to be used for positioning 
        self.xLabelRect = self.xLabel.get_rect()
        #I use the chart and background rect as guidelines for the positioning of the text
        self.xLabelRect.centerx = self.chart.centerx
        self.xLabelRect.bottom = self.background.bottom

        #same code executed for y axis label 
        self.yLabel = chartText.render(yLabel, True, self.textColour)
        #rotate the y label
        self.yLabel = pygame.transform.rotate(self.yLabel, 90)
        self.yLabelRect = self.yLabel.get_rect()
        #now use the center y coordinate and the left of the background rect for positioning 
        self.yLabelRect.centery = self.chart.centery
        self.yLabelRect.left = self.background.left

        #find the maximum x coordinate by comparing each last point of every line
        maxX = 0
        for line in self.points:
            #check there are points in the line bef
            if len(line) != 0:
                if line[-1][0] > maxX:
                    maxX = line[-1][0]
        #round x range up to nearest 10 
        xRange = math.ceil(maxX / 10)  * 10

        #calculates the difference there should be between labels in order to go from 0 to n 
        xScaleRatio = xRange / (numLabel-1)
        yScaleRatio = yRange / (numLabel-1)
        #calculates the distance in pixels between each label 
        xLabelDistance = self.chart.width / (numLabel-1)
        yLabelDistance = self.chart.height / (numLabel-1)
        #lists to store the final scales as well as their position on the screen in
        self.xScale = []
        self.yScale = []
        #loop through each label 
        for num in range(numLabel):
            #x axis 
            #calculate the value of the label using the current iteration number as well as the difference
            label = str(int(num * xScaleRatio))
            #find the height of the label 
            textSize = chartText.size(label)[1]
            #calculate the x position by adding onto chart left corner variable amount depending on iteration number 
            xCoord = self.chart.left + (num * xLabelDistance)
            #y coordinate is the same as the bottom of the chart. I minus a proportion of the text height so that the text is below the axes
            yCoord = self.chart.bottom + (textSize * 0.6)
            #add to the list to be stored 
            self.xScale.append((label, (xCoord, yCoord)))

            #y axis
            #calculate the value of the label using the current iteration number as well as the difference
            label = str(int(num * yScaleRatio))
            #find the width of the label
            textSize = chartText.size(label)[0]
            #x coordinate is the same as the left of the chart. I minus a proportion of the text width so that the text is next to the axes
            xCoord = self.chart.left - (textSize * 0.6)
            #calculate the x position by adding onto chart bottom position variable amount depending on iteration number 
            yCoord = self.chart.bottom - (num * yLabelDistance)
            #add to the list to be stored 
            self.yScale.append((label, (xCoord, yCoord)))

        #calculate ratio for x and y using chart dimensions and the range of each axis
        xRatio = self.chart.width / xRange
        yRatio = self.chart.height / yRange

        #loop through each coordinate 
        for lineIndex in range(len(self.points)):
            for index in range(len(self.points[lineIndex])):
                #these coordinates represent the position of the coordinate in the chart if the bottom left coordinate of the chart was the origin 
                newX = self.points[lineIndex][index][0] * xRatio
                newY = self.points[lineIndex][index][1] * yRatio

                #as the bottom left of the chart is not the origin, add the coordinate of the bottom left corner to the value calculated
                self.points[lineIndex][index] = (self.chart.left + newX, self.chart.bottom - newY)

    def update(self):
        #draw background of chart to screen
        pygame.draw.rect(window, self.firstColour, self.background)
        pygame.draw.rect(window, self.textColour, self.chart, 1)

        #loop through each label in the scale displaying them 
        for index in range(len(self.xScale)):
            #display x scale 
            displayText(chartText, self.xScale[index][0], self.xScale[index][1], self.textColour)
            #display y scale 
            displayText(chartText, self.yScale[index][0], self.yScale[index][1], self.textColour)

        #display the x and y axes labels
        window.blit(self.xLabel, self.xLabelRect)
        window.blit(self.yLabel, self.yLabelRect)

        for lineIndex, line in enumerate(self.points):
            for index in range(len(line)-1):
                #loop through each adjacent set of coordinates in the list and draw a line between them
                pygame.draw.line(window, self.lineColours[lineIndex], line[index], line[index+1])

                #draw circles to represent the points
                pygame.draw.circle(window, self.lineColours[lineIndex], line[index], self.pointRadius)

            if len(line) != 0:
                #before drawing last point to screen, check whether the line contains any data
                pygame.draw.circle(window, self.lineColours[lineIndex], line[-1], self.pointRadius)

def updateStatisticsDisplay(profileStats):
    #before calculating win rate, check whether games played is 0 to prevent division by 0 error 
    if profileStats["gamesPlayed"] != 0:
        winRate = round(profileStats["gamesWon"] / profileStats["gamesPlayed"], 2)
    else:
        winRate = "-"

    #before calculating hit rate, check whether number of turns is 0 to prevent division by 0 error 
    if profileStats["numTurns"] != 0:
        hitRate = round(profileStats["numHits"] / profileStats["numTurns"], 2)
    else:
        hitRate = "-"

    #store all the text elements in a list to be looped over when updating
    statisticsText = [
        textMessage(400, 100, profileStats["name"]),
        textMessage(550, 200, f"Games Played = {profileStats['gamesPlayed']}"),
        textMessage(550, 250, f"Games Won = {profileStats['gamesWon']}"),
        textMessage(550, 300, f"Games Lost = {profileStats['gamesLost']}"),
        textMessage(550, 350, f"Win Rate = {winRate}"),
        textMessage(550, 400, f"Number of turns = {profileStats['numTurns']}"),
        textMessage(550, 450, f"Number of misses = {profileStats['numMiss']}"),
        textMessage(550, 500, f"Number of hits = {profileStats['numHits']}"),
        textMessage(550, 550, f"Number of sinks = {profileStats['numSinks']}"),
        textMessage(550, 600, f"Hit Rate = {hitRate}"),
        #the last two text elements have default values in case the two properties haven't been assigned values yet
        textMessage(550, 650, f"Quickest Game = {profileStats['quickestGame'] if profileStats['quickestGame'] != None else '-'}"),
        textMessage(550, 700, f"Slowest Game = {profileStats['slowestGame'] if profileStats['slowestGame'] != None else '-'}"),
    ]

    #only display a graph if there is more than one point
    if len(profileStats["numTurnsWin"]) > 0 or len(profileStats["numTurnsLost"]) > 0:
        #if there is data for the graph, then display the graph 
        #win line is displayed in green and loss line is displayed in red
        numTurnsGraph = chart(25, 180, 350, 350, [profileStats["numTurnsWin"].copy(), profileStats["numTurnsLost"].copy()], 100, [(0,255,0), (255,0,0)], "Game Number", "Number of Turns")
    else:
        #else display a message to the user 
        numTurnsGraph = textMessage(200, 355, "NO DATA FOR GRAPH", backgroundRect=pygame.Rect(0,0,350,350))

    return statisticsText, numTurnsGraph


def statisticsWindow():
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt

    #initialise all objects on screen
    statisticsText, numTurnsGraph = updateStatisticsDisplay(profiles[currentProfile])

    resetButton = button(25, 555, 350, 50, "RESET DATA")

    backButton = button(25, 0, 50, 50, "<")
    #use the center of the username text to position the back button 
    backButton.surface.centery = statisticsText[0].centerY

    iconImg = profileImages[profiles[currentProfile]["profileIcon"]]
    #get rectangle to be used for positioning
    iconRect = iconImg.get_rect()
    #use the center of the username text to position the profile icon
    iconRect.center = (725, statisticsText[0].centerY)

    windowColour = colourValidation("windowColour")

    #pygame loop 
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status 
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        #loop through each text object displaying it to the screen 
        for text in statisticsText:
            text.update()
        #display graph or text element in place of graph
        numTurnsGraph.update()
        if resetButton.update():
            #when the reset button is pressed reset all the statistics values back to their default
            #this list stores the default values of each piece of data 
            assignValues = [0, 0, 0, 0, 0, 0, 0, None, None, [], []]
            #extract the keys from the dictionary and store in a list 
            keys = list(profiles[currentProfile].keys())

            #remove any keys not required to be reset
            keys = keys[:11]

            #loop through all the other keys setting the values back to default
            print(keys)
            for index, key in enumerate(keys):
                profiles[currentProfile][key] = assignValues[index]

            #update data displayed on screen to reflect the change in the dictionary
            statisticsText, numTurnsGraph = updateStatisticsDisplay(profiles[currentProfile])

        if backButton.update():
            #return to menu when the back button is pressed
            return (menuWindow, True, None)
        #draw profile icon to screen
        window.blit(iconImg, iconRect)

        #store the previous click and mouse position. These are used for the next frame with buttons
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

class slider:
    def __init__(self, x, y, width, height, text, minVal, maxVal, initialVal, sliderHeight=10, sliderPinDim=(10,30)):
        #background rectangle which contains all the other elements of the slider
        #used mainly for positioning of the other elements
        self.background = pygame.Rect(x, y, width, height)

        self.firstColour = colourValidation("firstColour")
        self.secondColour = colourValidation("secondColour")
        self.textColour = colourValidation("textColour")
        
        #text element will be positioned above the slider
        self.text = textMessage(self.background.centerx, 0, f"{text} {initialVal}")
        #by using the width of the lines, I can find the center y pos and the y pos of the background rectangle 
        self.text.centerY = y + (self.text.font.get_linesize() / 2)
        self.textContent = text

        self.slider = pygame.Rect(x, 0, width, sliderHeight)
        #find the centre y coordinate between the bottom of the text and the bottom of the background rectangle
        self.slider.centery = self.background.bottom - (height - self.text.font.get_linesize()) / 2 

        #I pass through the slider pin rectangle so I can easily customise the height and width of it if needed
        self.sliderPin = pygame.Rect(0, 0, sliderPinDim[0], sliderPinDim[1])
        self.sliderPin.centery = self.slider.centery

        self.selected = False
        #values used to calculate the current value of the slider
        self.minVal = minVal
        self.range = maxVal - minVal
        self.currentVal = initialVal

        #work out the position of the pin at the start
        self.sliderPin.centerx = self.slider.x + (initialVal / self.range) * self.slider.width

    def update(self):
        if click and self.sliderPin.collidepoint(mousePos[0], mousePos[1]):
            #if the mouse is currently hovering over the pin and is pressed, then the pin has been selected 
            #it is now active 
            self.selected = True
        elif click == False:
            #when the click is released, the selected is set back to False 
            self.selected = False

        if self.selected and mousePos[0] >= self.slider.x and mousePos[0] <= self.slider.right:
            #if the pin is currently active and the mouse position is in the slider bar range, then move the pin
            self.sliderPin.centerx = mousePos[0]
            #calculate the current value by working out the proportion of the way the slider is through the bar, multiplying by the range
            #and add the smallest value 
            self.currentVal = round(self.minVal + self.range * ((self.sliderPin.centerx - self.slider.x) / self.slider.width))
            #update the text for the slider to show the new value
            self.text.text = f"{self.textContent} {self.currentVal}"

        #display all elements to the screen in the correct positions, colours are currently hardcoded 
        pygame.draw.rect(window, self.firstColour, self.background)
        pygame.draw.rect(window, self.secondColour, self.slider)
        pygame.draw.rect(window, self.textColour, self.sliderPin)
        self.text.update()

def settingsWindow():
    #variables which I reassign in this function but are accessed by other functions without passing it
    global mousePos, click, prevMousePos, prevClick, dt

    #instantiate all text objects and store in a list to make them easy to update all at once in the game loop 
    text = [
        textMessage(400, 50, "SETTINGS"),
        textMessage(100, 150, "Window Colour"),
        textMessage(100, 275, "First Colour"),
        textMessage(100, 400, "Second Colour"),
        textMessage(100, 525, "Text Colour"),
        textMessage(100, 650, "Ship Colour"),
        textMessage(500, 150, "Hit Colour"),
        textMessage(500, 275, "Sink Colour"),
        textMessage(500, 400, "Miss Colour")
    ]

    #instantiate sliders and store in a list 
    sliders = [
        slider(450, 475, 300, 100, "Game Music", 0, 100, int(profiles[currentProfile]["gameMusicVol"]*100)),
        slider(450, 600, 300, 100, "Sound Effects", 0, 100, int(profiles[currentProfile]["soundEffectsVol"]*100))
    ]

    #instantiate general selector objects
    colourThemeSelectors = [
        selector(200, 100, 200, 100),
        selector(200, 225, 200, 100),
        selector(200, 350, 200, 100),
        selector(200, 475, 200, 100),
        selector(200, 600, 200, 100),
        selector(600, 100, 200, 100),
        selector(600, 225, 200, 100),
        selector(600, 350, 200, 100)
    ]
    #Update all the objects in the list to be colour selectors
    keys = list(profiles[currentProfile].keys())[13:21]

    for index in range(len(colourThemeSelectors)):
        colourThemeSelectors[index].data = colourSelector(colourThemeSelectors[index].surface, colours)
        colourThemeSelectors[index].currentItem = profiles[currentProfile][keys[index]]

    #instantiate button objects
    updateButton = button(450, 725, 300, 50, "UPDATE")
    resetButton = button(50, 725, 300, 50, "RESET")
    backButton = button(25, 25, 50, 50, "<")

    windowColour = colourValidation("windowColour")

    #pygame loop 
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                #return none to indicate that the whole window should be closed and the program should stop
                return (None, False, None)

        #clear the window after every frame 
        window.fill(windowColour)

        #store mouse position and left click status 
        mousePos = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()[0]

        #update colour selectors
        for colourSelect in colourThemeSelectors:
            colourSelect.update()

        #update all text objects
        for obj in text:
            obj.update()

        #update sliders
        for obj in sliders:
            obj.update()

        if updateButton.update():
            #get all keys in a list from the dictionary 
            keys = list(profiles[currentProfile].keys())

            #only loop through colour keys in the profiles which are between the index positions specificied:
            #this portion of the list refers to the keys only for colours
            for index, key in enumerate(keys[13:21]):
                #set the relevant current profile to the relevant colour selector current value 
                profiles[currentProfile][key] = colourThemeSelectors[index].currentItem

            #store changes to volume in profile and update volume
            profiles[currentProfile]["gameMusicVol"] = sliders[0].currentVal / sliders[0].range
            profiles[currentProfile]["soundEffectsVol"] = sliders[1].currentVal / sliders[1].range
            updateVolume(profiles[currentProfile]["gameMusicVol"], profiles[currentProfile]["soundEffectsVol"])

            #after updating all of the colours, return to the menu
            return (menuWindow, True, None)

        if resetButton.update():
            #get all keys in a list from the dictionary storing default values
            keys = list(defaultProfile.keys())
            #remove the first 2 keys as these are not to do with settings
            keys = keys[2:]

            #loop through all keys 
            for key in keys:
                #set the current profile settings back to the default settings stored 
                profiles[currentProfile][key] = defaultProfile[key]

            #update the volume back to the default value
            updateVolume(profiles[currentProfile]["gameMusicVol"], profiles[currentProfile]["soundEffectsVol"])

            #after reseting all the settings, return to the menu
            return (menuWindow, True, None)
            
        if backButton.update():
            #if the back button is pressed, then return to the menu 
            return (menuWindow, True, None)

        #store the previous click and mouse position. These are used for the next frame with buttons
        prevClick = click
        prevMousePos = mousePos

        #update window to user 
        pygame.display.update()
        dt = clock.tick(fps) / 1000

def updateVolume(gameMusicVol, soundEffectsVol):
    #loop through dictionary updating sound effects volume 
    for key in soundEffects:
        soundEffects[key].set_volume(soundEffectsVol)

    #set background music volume
    pygame.mixer.music.set_volume(gameMusicVol)

#load profile images from profileIcons and store in a dictionary to be used without having to load them each time 
profileImages = {}
for img in range(4):
    profileImages[f"icon{img+1}.png"] = pygame.image.load(f"profileIcons/icon{img+1}.png").convert_alpha()

#variables required for controlling which page the program is on
gameRunning = True 
currentWindow = menuWindow
parameters = None 

#begin background music
pygame.mixer.music.load("music/background.mp3")
pygame.mixer.music.set_volume(1)
pygame.mixer.music.play(loops=-1)

#main game loop 
while gameRunning:
    #I use this validation to ensure there are no errors when trying to pass parameters through
    if parameters != None:
        #Only pass through parameters if there are any 
        currentWindow, gameRunning, parameters = currentWindow(parameters)
    else:
        currentWindow, gameRunning, parameters = currentWindow()

    #store the previous click and mouse position. These are used for the next frame with buttons and placing ships exc
    prevClick = click
    prevMousePos = mousePos

#close the window
pygame.quit()

#at the end of the program running, store all profiles using a json string in a text document to be opened for next time
#convert profiles into a JSON string 
jsonObject = json.dumps(profiles)
#store in the file 
file = open("profiles.txt", "w")
file.write(jsonObject)
file.close()

#ideas of sounds:
#   -Button press
#   -Typing effect 
#   -Ship placement - same as button click
#   -Ship hit/miss/sunk
#   -beep sound for next player to take turn 
#   -win screen sound 

#Things left to do:
#-Reset button to reset settings back to default 
#-Implement game sound effects and music
#-Add functionality to sliders controling volume
#-Tidy up game and win window making them look nicer 
#-Display statistics for win window


