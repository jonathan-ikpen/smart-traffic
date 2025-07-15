# LAG
# NO. OF VEHICLES IN SIGNAL CLASS
# stops not used
# DISTRIBUTION
# BUS TOUCHING ON TURNS
# Distribution using python class

# *** IMAGE XY COOD IS TOP LEFT
import random
import math
import time
import threading
# from vehicle_detection import detection
import pygame
import sys
import os

# options={
#    'model':'./cfg/yolo.cfg',     #specifying the path of model
#    'load':'./bin/yolov2.weights',   #weights
#    'threshold':0.3     #minimum confidence factor to create a box, greater than 0.3 good
# }

# tfnet=TFNet(options)    #READ ABOUT TFNET

show_summary = None  # Will hold summary_lines when simulation ends


# =============================
# Default values of signal times
# =============================
defaultRed = 150
defaultYellow = 5
defaultGreen = 20
defaultMinimum = 10
defaultMaximum = 60

signals = []
noOfSignals = 4
simTime = 10       # change this to change time of simulation 300
timeElapsed = 0

currentGreen = 0   # Indicates which signal is green
nextGreen = (currentGreen+1)%noOfSignals
currentYellow = 0   # Indicates whether yellow signal is on or off 

# Average times for vehicles to pass the intersection
carTime = 2
bikeTime = 1
rickshawTime = 2.25 
busTime = 2.5
truckTime = 2.5

# Count of cars at a traffic signal
noOfCars = 0
noOfBikes = 0
noOfBuses =0
noOfTrucks = 0
noOfRickshaws = 0
noOfLanes = 2

# Red signal time at which cars will be detected at a signal
detectionTime = 5

speeds = {'car':2.25, 'bus':1.8, 'truck':1.8, 'rickshaw':2, 'bike':2.5}  # average speeds of vehicles

# Coordinates of start
x = {'right':[0,0,0], 'down':[755,727,697], 'left':[1400,1400,1400], 'up':[602,627,657]}    
y = {'right':[348,370,398], 'down':[0,0,0], 'left':[498,466,436], 'up':[800,800,800]}

vehicles = {'right': {0:[], 1:[], 2:[], 'crossed':0}, 'down': {0:[], 1:[], 2:[], 'crossed':0}, 'left': {0:[], 1:[], 2:[], 'crossed':0}, 'up': {0:[], 1:[], 2:[], 'crossed':0}}
vehicleTypes = {0:'car', 1:'bus', 2:'truck', 3:'rickshaw', 4:'bike'}
directionNumbers = {0:'right', 1:'down', 2:'left', 3:'up'}

# Coordinates of signal image, timer, and vehicle count
signalCoods = [(530,230),(810,230),(810,570),(530,570)]
signalTimerCoods = [(530,210),(810,210),(810,550),(530,550)]
vehicleCountCoods = [(480,210),(880,210),(880,550),(480,550)]
vehicleCountTexts = ["0", "0", "0", "0"]

# Coordinates of stop lines
stopLines = {'right': 590, 'down': 330, 'left': 800, 'up': 535}
defaultStop = {'right': 580, 'down': 320, 'left': 810, 'up': 545}
stops = {'right': [580,580,580], 'down': [320,320,320], 'left': [810,810,810], 'up': [545,545,545]}

mid = {'right': {'x':705, 'y':445}, 'down': {'x':695, 'y':450}, 'left': {'x':695, 'y':425}, 'up': {'x':695, 'y':400}}
rotationAngle = 3

# Gap between vehicles
gap = 15    # stopping gap
gap2 = 15   # moving gap

pygame.init()
simulation = pygame.sprite.Group()


class TrafficSignal:
    """
    Represents a traffic signal with its timing and state.
    """
    def __init__(self, red, yellow, green, minimum, maximum):
        self.red = red
        self.yellow = yellow
        self.green = green
        self.minimum = minimum
        self.maximum = maximum
        self.signalText = "30"
        self.totalGreenTime = 0
        

class Vehicle(pygame.sprite.Sprite):
    """
    Represents a vehicle in the simulation.
    """
    def __init__(self, lane, vehicleClass, direction_number, direction, will_turn):
        super().__init__()
        self.lane = lane
        self.vehicleClass = vehicleClass
        self.speed = speeds[vehicleClass]
        self.direction_number = direction_number
        self.direction = direction
        self.x = x[direction][lane]
        self.y = y[direction][lane]
        self.crossed = 0
        self.willTurn = will_turn
        self.turned = 0
        self.rotateAngle = 0
        vehicles[direction][lane].append(self)
        self.index = len(vehicles[direction][lane]) - 1
        path = "images/" + direction + "/" + vehicleClass + ".png"
        self.originalImage = pygame.image.load(path)
        self.currentImage = pygame.image.load(path)
        # Set stop position
        if direction == 'right':
            if len(vehicles[direction][lane]) > 1 and vehicles[direction][lane][self.index-1].crossed == 0:
                self.stop = vehicles[direction][lane][self.index-1].stop - vehicles[direction][lane][self.index-1].currentImage.get_rect().width - gap
            else:
                self.stop = defaultStop[direction]
            temp = self.currentImage.get_rect().width + gap
            x[direction][lane] -= temp
            stops[direction][lane] -= temp
        elif direction == 'left':
            if len(vehicles[direction][lane]) > 1 and vehicles[direction][lane][self.index-1].crossed == 0:
                self.stop = vehicles[direction][lane][self.index-1].stop + vehicles[direction][lane][self.index-1].currentImage.get_rect().width + gap
            else:
                self.stop = defaultStop[direction]
            temp = self.currentImage.get_rect().width + gap
            x[direction][lane] += temp
            stops[direction][lane] += temp
        elif direction == 'down':
            if len(vehicles[direction][lane]) > 1 and vehicles[direction][lane][self.index-1].crossed == 0:
                self.stop = vehicles[direction][lane][self.index-1].stop - vehicles[direction][lane][self.index-1].currentImage.get_rect().height - gap
            else:
                self.stop = defaultStop[direction]
            temp = self.currentImage.get_rect().height + gap
            y[direction][lane] -= temp
            stops[direction][lane] -= temp
        elif direction == 'up':
            if len(vehicles[direction][lane]) > 1 and vehicles[direction][lane][self.index-1].crossed == 0:
                self.stop = vehicles[direction][lane][self.index-1].stop + vehicles[direction][lane][self.index-1].currentImage.get_rect().height + gap
            else:
                self.stop = defaultStop[direction]
            temp = self.currentImage.get_rect().height + gap
            y[direction][lane] += temp
            stops[direction][lane] += temp
        simulation.add(self)

    def render(self, screen):
        screen.blit(self.currentImage, (self.x, self.y))

    def move(self):
        if(self.direction=='right'):
            if(self.crossed==0 and self.x+self.currentImage.get_rect().width>stopLines[self.direction]):   # if the image has crossed stop line now
                self.crossed = 1
                vehicles[self.direction]['crossed'] += 1
            if(self.willTurn==1):
                if(self.crossed==0 or self.x+self.currentImage.get_rect().width<mid[self.direction]['x']):
                    if((self.x+self.currentImage.get_rect().width<=self.stop or (currentGreen==0 and currentYellow==0) or self.crossed==1) and (self.index==0 or self.x+self.currentImage.get_rect().width<(vehicles[self.direction][self.lane][self.index-1].x - gap2) or vehicles[self.direction][self.lane][self.index-1].turned==1)):                
                        self.x += self.speed
                else:   
                    if(self.turned==0):
                        self.rotateAngle += rotationAngle
                        self.currentImage = pygame.transform.rotate(self.originalImage, -self.rotateAngle)
                        self.x += 2
                        self.y += 1.8
                        if(self.rotateAngle==90):
                            self.turned = 1
                            # path = "images/" + directionNumbers[((self.direction_number+1)%noOfSignals)] + "/" + self.vehicleClass + ".png"
                            # self.x = mid[self.direction]['x']
                            # self.y = mid[self.direction]['y']
                            # self.image = pygame.image.load(path)
                    else:
                        if(self.index==0 or self.y+self.currentImage.get_rect().height<(vehicles[self.direction][self.lane][self.index-1].y - gap2) or self.x+self.currentImage.get_rect().width<(vehicles[self.direction][self.lane][self.index-1].x - gap2)):
                            self.y += self.speed
            else: 
                if((self.x+self.currentImage.get_rect().width<=self.stop or self.crossed == 1 or (currentGreen==0 and currentYellow==0)) and (self.index==0 or self.x+self.currentImage.get_rect().width<(vehicles[self.direction][self.lane][self.index-1].x - gap2) or (vehicles[self.direction][self.lane][self.index-1].turned==1))):                
                # (if the image has not reached its stop coordinate or has crossed stop line or has green signal) and (it is either the first vehicle in that lane or it is has enough gap to the next vehicle in that lane)
                    self.x += self.speed  # move the vehicle



        elif(self.direction=='down'):
            if(self.crossed==0 and self.y+self.currentImage.get_rect().height>stopLines[self.direction]):
                self.crossed = 1
                vehicles[self.direction]['crossed'] += 1
            if(self.willTurn==1):
                if(self.crossed==0 or self.y+self.currentImage.get_rect().height<mid[self.direction]['y']):
                    if((self.y+self.currentImage.get_rect().height<=self.stop or (currentGreen==1 and currentYellow==0) or self.crossed==1) and (self.index==0 or self.y+self.currentImage.get_rect().height<(vehicles[self.direction][self.lane][self.index-1].y - gap2) or vehicles[self.direction][self.lane][self.index-1].turned==1)):                
                        self.y += self.speed
                else:   
                    if(self.turned==0):
                        self.rotateAngle += rotationAngle
                        self.currentImage = pygame.transform.rotate(self.originalImage, -self.rotateAngle)
                        self.x -= 2.5
                        self.y += 2
                        if(self.rotateAngle==90):
                            self.turned = 1
                    else:
                        if(self.index==0 or self.x>(vehicles[self.direction][self.lane][self.index-1].x + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width + gap2) or self.y<(vehicles[self.direction][self.lane][self.index-1].y - gap2)):
                            self.x -= self.speed
            else: 
                if((self.y+self.currentImage.get_rect().height<=self.stop or self.crossed == 1 or (currentGreen==1 and currentYellow==0)) and (self.index==0 or self.y+self.currentImage.get_rect().height<(vehicles[self.direction][self.lane][self.index-1].y - gap2) or (vehicles[self.direction][self.lane][self.index-1].turned==1))):                
                    self.y += self.speed
            
        elif(self.direction=='left'):
            if(self.crossed==0 and self.x<stopLines[self.direction]):
                self.crossed = 1
                vehicles[self.direction]['crossed'] += 1
            if(self.willTurn==1):
                if(self.crossed==0 or self.x>mid[self.direction]['x']):
                    if((self.x>=self.stop or (currentGreen==2 and currentYellow==0) or self.crossed==1) and (self.index==0 or self.x>(vehicles[self.direction][self.lane][self.index-1].x + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width + gap2) or vehicles[self.direction][self.lane][self.index-1].turned==1)):                
                        self.x -= self.speed
                else: 
                    if(self.turned==0):
                        self.rotateAngle += rotationAngle
                        self.currentImage = pygame.transform.rotate(self.originalImage, -self.rotateAngle)
                        self.x -= 1.8
                        self.y -= 2.5
                        if(self.rotateAngle==90):
                            self.turned = 1
                            # path = "images/" + directionNumbers[((self.direction_number+1)%noOfSignals)] + "/" + self.vehicleClass + ".png"
                            # self.x = mid[self.direction]['x']
                            # self.y = mid[self.direction]['y']
                            # self.currentImage = pygame.image.load(path)
                    else:
                        if(self.index==0 or self.y>(vehicles[self.direction][self.lane][self.index-1].y + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().height +  gap2) or self.x>(vehicles[self.direction][self.lane][self.index-1].x + gap2)):
                            self.y -= self.speed
            else: 
                if((self.x>=self.stop or self.crossed == 1 or (currentGreen==2 and currentYellow==0)) and (self.index==0 or self.x>(vehicles[self.direction][self.lane][self.index-1].x + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width + gap2) or (vehicles[self.direction][self.lane][self.index-1].turned==1))):                
                # (if the image has not reached its stop coordinate or has crossed stop line or has green signal) and (it is either the first vehicle in that lane or it is has enough gap to the next vehicle in that lane)
                    self.x -= self.speed  # move the vehicle    
            # if((self.x>=self.stop or self.crossed == 1 or (currentGreen==2 and currentYellow==0)) and (self.index==0 or self.x>(vehicles[self.direction][self.lane][self.index-1].x + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width + gap2))):                
            #     self.x -= self.speed
        elif(self.direction=='up'):
            if(self.crossed==0 and self.y<stopLines[self.direction]):
                self.crossed = 1
                vehicles[self.direction]['crossed'] += 1
            if(self.willTurn==1):
                if(self.crossed==0 or self.y>mid[self.direction]['y']):
                    if((self.y>=self.stop or (currentGreen==3 and currentYellow==0) or self.crossed == 1) and (self.index==0 or self.y>(vehicles[self.direction][self.lane][self.index-1].y + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().height +  gap2) or vehicles[self.direction][self.lane][self.index-1].turned==1)):
                        self.y -= self.speed
                else:   
                    if(self.turned==0):
                        self.rotateAngle += rotationAngle
                        self.currentImage = pygame.transform.rotate(self.originalImage, -self.rotateAngle)
                        self.x += 1
                        self.y -= 1
                        if(self.rotateAngle==90):
                            self.turned = 1
                    else:
                        if(self.index==0 or self.x<(vehicles[self.direction][self.lane][self.index-1].x - vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width - gap2) or self.y>(vehicles[self.direction][self.lane][self.index-1].y + gap2)):
                            self.x += self.speed
            else: 
                if((self.y>=self.stop or self.crossed == 1 or (currentGreen==3 and currentYellow==0)) and (self.index==0 or self.y>(vehicles[self.direction][self.lane][self.index-1].y + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().height + gap2) or (vehicles[self.direction][self.lane][self.index-1].turned==1))):                
                    self.y -= self.speed

# Initialization of signals with default values
def initialize():
    ts1 = TrafficSignal(0, defaultYellow, defaultGreen, defaultMinimum, defaultMaximum)
    signals.append(ts1)
    ts2 = TrafficSignal(ts1.red+ts1.yellow+ts1.green, defaultYellow, defaultGreen, defaultMinimum, defaultMaximum)
    signals.append(ts2)
    ts3 = TrafficSignal(defaultRed, defaultYellow, defaultGreen, defaultMinimum, defaultMaximum)
    signals.append(ts3)
    ts4 = TrafficSignal(defaultRed, defaultYellow, defaultGreen, defaultMinimum, defaultMaximum)
    signals.append(ts4)
    repeat()

# Set time according to formula
def setTime():
    global noOfCars, noOfBikes, noOfBuses, noOfTrucks, noOfRickshaws, noOfLanes
    global carTime, busTime, truckTime, rickshawTime, bikeTime
    os.system("say detecting vehicles, "+directionNumbers[(currentGreen+1)%noOfSignals])
#    detection_result=detection(currentGreen,tfnet)
#    greenTime = math.ceil(((noOfCars*carTime) + (noOfRickshaws*rickshawTime) + (noOfBuses*busTime) + (noOfBikes*bikeTime))/(noOfLanes+1))
#    if(greenTime<defaultMinimum):
#       greenTime = defaultMinimum
#    elif(greenTime>defaultMaximum):
#       greenTime = defaultMaximum
    # greenTime = len(vehicles[currentGreen][0])+len(vehicles[currentGreen][1])+len(vehicles[currentGreen][2])
    # noOfVehicles = len(vehicles[directionNumbers[nextGreen]][1])+len(vehicles[directionNumbers[nextGreen]][2])-vehicles[directionNumbers[nextGreen]]['crossed']
    # print("no. of vehicles = ",noOfVehicles)
    noOfCars, noOfBuses, noOfTrucks, noOfRickshaws, noOfBikes = 0,0,0,0,0
    for j in range(len(vehicles[directionNumbers[nextGreen]][0])):
        vehicle = vehicles[directionNumbers[nextGreen]][0][j]
        if(vehicle.crossed==0):
            vclass = vehicle.vehicleClass
            # print(vclass)
            noOfBikes += 1
    for i in range(1,3):
        for j in range(len(vehicles[directionNumbers[nextGreen]][i])):
            vehicle = vehicles[directionNumbers[nextGreen]][i][j]
            if(vehicle.crossed==0):
                vclass = vehicle.vehicleClass
                # print(vclass)
                if(vclass=='car'):
                    noOfCars += 1
                elif(vclass=='bus'):
                    noOfBuses += 1
                elif(vclass=='truck'):
                    noOfTrucks += 1
                elif(vclass=='rickshaw'):
                    noOfRickshaws += 1
    # print(noOfCars)
    greenTime = math.ceil(((noOfCars*carTime) + (noOfRickshaws*rickshawTime) + (noOfBuses*busTime) + (noOfTrucks*truckTime)+ (noOfBikes*bikeTime))/(noOfLanes+1))
    # greenTime = math.ceil((noOfVehicles)/noOfLanes) 
    print('Green Time: ',greenTime)
    if(greenTime<defaultMinimum):
        greenTime = defaultMinimum
    elif(greenTime>defaultMaximum):
        greenTime = defaultMaximum
    # greenTime = random.randint(15,50)
    signals[(currentGreen+1)%(noOfSignals)].green = greenTime
   
def repeat():
    global currentGreen, currentYellow, nextGreen
    while(signals[currentGreen].green>0):   # while the timer of current green signal is not zero
        printStatus()
        updateValues()
        if(signals[(currentGreen+1)%(noOfSignals)].red==detectionTime):    # set time of next green signal 
            thread = threading.Thread(name="detection",target=setTime, args=())
            thread.daemon = True
            thread.start()
            # setTime()
        time.sleep(1)
    currentYellow = 1   # set yellow signal on
    vehicleCountTexts[currentGreen] = "0"
    # reset stop coordinates of lanes and vehicles 
    for i in range(0,3):
        stops[directionNumbers[currentGreen]][i] = defaultStop[directionNumbers[currentGreen]]
        for vehicle in vehicles[directionNumbers[currentGreen]][i]:
            vehicle.stop = defaultStop[directionNumbers[currentGreen]]
    while(signals[currentGreen].yellow>0):  # while the timer of current yellow signal is not zero
        printStatus()
        updateValues()
        time.sleep(1)
    currentYellow = 0   # set yellow signal off
    
    # reset all signal times of current signal to default times
    signals[currentGreen].green = defaultGreen
    signals[currentGreen].yellow = defaultYellow
    signals[currentGreen].red = defaultRed
       
    currentGreen = nextGreen # set next signal as green signal
    nextGreen = (currentGreen+1)%noOfSignals    # set next green signal
    signals[nextGreen].red = signals[currentGreen].yellow+signals[currentGreen].green    # set the red time of next to next signal as (yellow time + green time) of next signal
    repeat()     

# Print the signal timers on cmd
def printStatus():                                                                                           
    for i in range(0, noOfSignals):
        if(i==currentGreen):
            if(currentYellow==0):
                print(" GREEN TS",i+1,"-> r:",signals[i].red," y:",signals[i].yellow," g:",signals[i].green)
            else:
                print("YELLOW TS",i+1,"-> r:",signals[i].red," y:",signals[i].yellow," g:",signals[i].green)
        else:
            print("   RED TS",i+1,"-> r:",signals[i].red," y:",signals[i].yellow," g:",signals[i].green)
    print()

# Update values of the signal timers after every second
def updateValues():
    for i in range(0, noOfSignals):
        if(i==currentGreen):
            if(currentYellow==0):
                signals[i].green-=1
                signals[i].totalGreenTime+=1
            else:
                signals[i].yellow-=1
        else:
            signals[i].red-=1

# Generating vehicles in the simulation
def generateVehicles():
    while(True):
        vehicle_type = random.randint(0,4)
        if(vehicle_type==4):
            lane_number = 0
        else:
            lane_number = random.randint(0,1) + 1
        will_turn = 0
        if(lane_number==2):
            temp = random.randint(0,4)
            if(temp<=2):
                will_turn = 1
            elif(temp>2):
                will_turn = 0
        temp = random.randint(0,999)
        direction_number = 0
        a = [400,800,900,1000]
        if(temp<a[0]):
            direction_number = 0
        elif(temp<a[1]):
            direction_number = 1
        elif(temp<a[2]):
            direction_number = 2
        elif(temp<a[3]):
            direction_number = 3
        Vehicle(lane_number, vehicleTypes[vehicle_type], direction_number, directionNumbers[direction_number], will_turn)
        time.sleep(0.75)

def simulationTime():
    global timeElapsed, simTime
    while(True):
        timeElapsed += 1
        time.sleep(1)
        if(timeElapsed==simTime):
            totalVehicles = 0
            print('Lane-wise Vehicle Counts')
            for i in range(noOfSignals):
                print('Lane',i+1,':',vehicles[directionNumbers[i]]['crossed'])
                totalVehicles += vehicles[directionNumbers[i]]['crossed']
            print('Total vehicles passed: ',totalVehicles)
            print('Total time passed: ',timeElapsed)
            print('No. of vehicles passed per unit time: ',(float(totalVehicles)/float(timeElapsed)))
            os._exit(1)

def simulationTimeNew():
    global timeElapsed, simTime, show_summary
    while(True):
        timeElapsed += 1
        time.sleep(1)
        if(timeElapsed==simTime):
            totalVehicles = 0
            summary_lines = []
            summary_lines.append('Lane-wise Vehicle Counts')
            for i in range(noOfSignals):
                line = f'Lane {i+1} : {vehicles[directionNumbers[i]]["crossed"]}'
                print(line)
                summary_lines.append(line)
                totalVehicles += vehicles[directionNumbers[i]]['crossed']
            summary_lines.append(f'Total vehicles passed:  {totalVehicles}')
            summary_lines.append(f'Total time passed:  {timeElapsed}')
            summary_lines.append(f'No. of vehicles passed per unit time:  {float(totalVehicles)/float(timeElapsed)}')
            for line in summary_lines[1:]:
                print(line)
            show_summary = summary_lines  # Set the flag
            return  # Exit the thread             

def show_summary_window(summary_lines):
    pygame.quit()
    pygame.init()
    screen = pygame.display.set_mode((1400, 800), pygame.RESIZABLE)
    pygame.display.set_caption("Simulation Summary")
    font = pygame.font.SysFont(None, 35) # Use a monospaced font for better alignment "consolas"
    running = True
    while running:
        screen.fill((0, 0, 0))  # Always fill the whole window
        win_w, win_h = screen.get_size()
        # Calculate vertical centering
        total_height = len(summary_lines) * 60
        start_y = (win_h - total_height) // 2
        left_margin = 400  # Pixels from the left edge

        # Draw table
        for idx, line in enumerate(summary_lines):
            text = font.render(line, True, (255, 255, 255))
            # text_rect = text.get_rect(center=(win_w // 2, start_y + idx * 60 + 30))

            text_rect = text.get_rect()
            text_rect.topleft = (left_margin, start_y + idx * 60)
            screen.blit(text, text_rect)
        pygame.display.update()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
    pygame.quit()
    os._exit(0)

class Main:
    """
    Main simulation class. Handles initialization, event loop, and rendering.
    """
    def __init__(self):
        # Thread safety: Use a lock for vehicle and signal updates
        self.lock = threading.Lock()

        # Start simulation threads
        self.thread4 = threading.Thread(name="simulationTimeNew", target=simulationTimeNew, args=())
        self.thread4.daemon = True
        self.thread4.start()

        self.thread2 = threading.Thread(name="initialization", target=initialize, args=())
        self.thread2.daemon = True
        self.thread2.start()

        # Colours
        self.black = (0, 0, 0)
        self.white = (255, 255, 255)
        self.blue = (0, 0, 255)
        self.green = (0, 128, 0)
        self.red = (255, 0, 0)
        self.yellow = (255, 255, 0)

        # Screensize
        self.screenWidth = 1400
        self.screenHeight = 800
        self.screenSize = (self.screenWidth, self.screenHeight)

        # Setting background image i.e. image of intersection
        self.background = pygame.image.load('images/mod_int.png')

        self.screen = pygame.display.set_mode(self.screenSize, pygame.RESIZABLE)
        pygame.display.set_caption("SIMULATION")

        # Loading signal images and font
        self.redSignal = pygame.image.load('images/signals/red.png')
        self.yellowSignal = pygame.image.load('images/signals/yellow.png')
        self.greenSignalImg = pygame.image.load('images/signals/green.png')
        self.font = pygame.font.Font(None, 30)

        self.thread3 = threading.Thread(name="generateVehicles", target=generateVehicles, args=())
        self.thread3.daemon = True
        self.thread3.start()

        # Simulation state
        self.paused = False

        # Instructions
        self.instructions = [
            "Press P to Pause/Resume",
            "Press R to Reset",
            "Press Q or Close to Quit"
        ]

        self.run_center()

    def draw_instructions(self):
        for idx, text in enumerate(self.instructions):
            instr = self.font.render(text, True, self.blue, self.white)
            self.screen.blit(instr, (20, 20 + idx * 25))

    def draw_waiting_and_green(self):
        # Show waiting vehicles and green time calculation for each signal
        for i in range(noOfSignals):
            waiting = sum(1 for lane in range(3) for v in vehicles[directionNumbers[i]][lane] if v.crossed == 0)
            waitingText = self.font.render(f"Waiting: {waiting}", True, self.blue, self.white)
            greenTimeText = self.font.render(f"Green: {signals[i].green}", True, self.green, self.white)
            # 0: right, 1: down, 2: left, 3: up
            if i == 0:  # right
                wx = vehicleCountCoods[i][0] - 120
                wy = vehicleCountCoods[i][1]
            elif i == 1:  # down
                wx = vehicleCountCoods[i][0]
                wy = vehicleCountCoods[i][1] + 70
            elif i == 2:  # left
                wx = vehicleCountCoods[i][0] + 70
                wy = vehicleCountCoods[i][1]
            elif i == 3:  # up (TS4)
                wx = vehicleCountCoods[i][0] - 120  # Move far left, away from lane
                wy = vehicleCountCoods[i][1] + 70
            else:
                wx = vehicleCountCoods[i][0]
                wy = vehicleCountCoods[i][1] + 30
            self.screen.blit(waitingText, (wx, wy))
            self.screen.blit(greenTimeText, (wx, wy + 25))

    def highlight_active_signal(self):
        # Draw a thick border around the traffic light image of the currently green signal
        i = currentGreen
        x0, y0 = signalCoods[i]
        # Get the size of the signal image (assume all signals are same size)
        signal_img = self.greenSignalImg if currentYellow == 0 else self.yellowSignal
        w, h = signal_img.get_width(), signal_img.get_height()
        # Draw a thick border (multiple rectangles for thickness)
        border_color = self.yellow
        border_thickness = 8
        for t in range(border_thickness):
            pygame.draw.rect(self.screen, border_color, (x0 - t, y0 - t, w + 2*t, h + 2*t), 1)
    
    def highlight_active_signal_center(self, offset_x=0, offset_y=0):
        # Draw a thick border around the traffic light image of the currently green signal
        i = currentGreen
        x0, y0 = signalCoods[i]
        # Get the size of the signal image (assume all signals are same size)
        signal_img = self.greenSignalImg if currentYellow == 0 else self.yellowSignal
        w, h = signal_img.get_width(), signal_img.get_height()
        # Draw a thick border (multiple rectangles for thickness)
        border_color = self.yellow
        border_thickness = 8
        for t in range(border_thickness):
            pygame.draw.rect(
                self.screen,
                border_color,
                (x0 + offset_x - t, y0 + offset_y - t, w + 2*t, h + 2*t),
                1
            )

    def get_center_offset(self):
        win_w, win_h = self.screen.get_size()
        bg_w, bg_h = self.background.get_width(), self.background.get_height()
        offset_x = (win_w - bg_w) // 2
        offset_y = (win_h - bg_h) // 2
        return offset_x, offset_y

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p:
                        self.paused = not self.paused
                    elif event.key == pygame.K_r:
                        # Reset simulation (restarts process)
                        os.execl(sys.executable, sys.executable, *sys.argv)
                    elif event.key == pygame.K_q:
                        sys.exit()

            if self.paused:
                pauseText = self.font.render("PAUSED", True, self.red, self.white)
                self.screen.blit(self.background, (0, 0))
                self.screen.blit(pauseText, (self.screenWidth//2 - 50, self.screenHeight//2))
                self.draw_instructions()
                pygame.display.update()
                continue

            self.screen.blit(self.background, (0, 0))   # display background in simulation
            for i in range(0, noOfSignals):  # display signal and set timer according to current status: green, yello, or red
                if i == currentGreen:
                    if currentYellow == 1:
                        if signals[i].yellow == 0:
                            signals[i].signalText = "STOP"
                        else:
                            signals[i].signalText = signals[i].yellow
                        self.screen.blit(self.yellowSignal, signalCoods[i])
                    else:
                        if signals[i].green == 0:
                            signals[i].signalText = "SLOW"
                        else:
                            signals[i].signalText = signals[i].green
                        self.screen.blit(self.greenSignalImg, signalCoods[i])
                else:
                    if signals[i].red <= 10:
                        if signals[i].red == 0:
                            signals[i].signalText = "GO"
                        else:
                            signals[i].signalText = signals[i].red
                    else:
                        signals[i].signalText = "---"
                    self.screen.blit(self.redSignal, signalCoods[i])
            signalTexts = ["", "", "", ""]

            # display signal timer and vehicle count
            for i in range(0, noOfSignals):
                signalTexts[i] = self.font.render(str(signals[i].signalText), True, self.white, self.black)
                self.screen.blit(signalTexts[i], signalTimerCoods[i])
                displayText = vehicles[directionNumbers[i]]['crossed']
                vehicleCountTexts[i] = self.font.render(str(displayText), True, self.black, self.white)
                self.screen.blit(vehicleCountTexts[i], vehicleCountCoods[i])

            timeElapsedText = self.font.render(("Time Elapsed: " + str(timeElapsed)), True, self.white, self.black)
            self.screen.blit(timeElapsedText, (1100, 50))

            # Draw improvements
            self.draw_instructions()
            # self.draw_waiting_and_green()
            self.highlight_active_signal()

            # display the vehicles
            for vehicle in simulation:
                self.screen.blit(vehicle.currentImage, [vehicle.x, vehicle.y])
                vehicle.move()
            pygame.display.update()

    
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p:
                        self.paused = not self.paused
                    elif event.key == pygame.K_r:
                        os.execl(sys.executable, sys.executable, *sys.argv)
                    elif event.key == pygame.K_q:
                        sys.exit()

            offset_x, offset_y = self.get_center_offset()

            if self.paused:
                pauseText = self.font.render("PAUSED", True, self.red, self.white)
                self.screen.fill(self.black)
                self.screen.blit(self.background, (offset_x, offset_y))
                self.screen.blit(pauseText, (self.screenWidth//2 - 50 + offset_x, self.screenHeight//2 + offset_y))
                self.draw_instructions()
                pygame.display.update()
                continue

            self.screen.fill(self.black)
            self.screen.blit(self.background, (offset_x, offset_y))

            for i in range(0, noOfSignals):
                img = self.redSignal
                if i == currentGreen:
                    if currentYellow == 1:
                        img = self.yellowSignal
                    else:
                        img = self.greenSignalImg
                self.screen.blit(img, (signalCoods[i][0] + offset_x, signalCoods[i][1] + offset_y))

            # display signal timer and vehicle count
            for i in range(0, noOfSignals):
                signalText = self.font.render(str(signals[i].signalText), True, self.white, self.black)
                self.screen.blit(signalText, (signalTimerCoods[i][0] + offset_x, signalTimerCoods[i][1] + offset_y))
                displayText = vehicles[directionNumbers[i]]['crossed']
                vehicleCountText = self.font.render(str(displayText), True, self.black, self.white)
                self.screen.blit(vehicleCountText, (vehicleCountCoods[i][0] + offset_x, vehicleCountCoods[i][1] + offset_y))

            timeElapsedText = self.font.render(("Time Elapsed: " + str(timeElapsed)), True, self.black, self.white)
            self.screen.blit(timeElapsedText, (1100 + offset_x, 100 + offset_y))

            # Draw improvements (update these methods to accept offset_x, offset_y if needed)
            self.draw_instructions()
            # self.draw_waiting_and_green(offset_x, offset_y)
            self.highlight_active_signal_center(offset_x, offset_y)

            # display the vehicles
            for vehicle in simulation:
                self.screen.blit(vehicle.currentImage, [vehicle.x + offset_x, vehicle.y + offset_y])
                vehicle.move()
            pygame.display.update()

    def run_center(self):
        global show_summary
        while True:
            if show_summary is not None:
                pygame.quit()
                show_summary_window(show_summary)
                return
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p:
                        self.paused = not self.paused
                    elif event.key == pygame.K_r:
                        os.execl(sys.executable, sys.executable, *sys.argv)
                    elif event.key == pygame.K_q:
                        sys.exit()

            offset_x, offset_y = self.get_center_offset()

            if self.paused:
                pauseText = self.font.render("PAUSED", True, self.red, self.white)
                self.screen.fill(self.black)
                self.screen.blit(self.background, (offset_x, offset_y))
                self.screen.blit(
                    pauseText,
                    (self.screenWidth // 2 - 50 + offset_x, self.screenHeight // 2 + offset_y)
                )
                self.draw_instructions()
                pygame.display.update()
                continue

            self.screen.fill(self.black)
            self.screen.blit(self.background, (offset_x, offset_y))

            # --- Update signalText for each signal (countdown logic) ---
            for i in range(noOfSignals):
                if i == currentGreen:
                    if currentYellow == 1:
                        if signals[i].yellow == 0:
                            signals[i].signalText = "STOP"
                        else:
                            signals[i].signalText = signals[i].yellow
                    else:
                        if signals[i].green == 0:
                            signals[i].signalText = "SLOW"
                        else:
                            signals[i].signalText = signals[i].green
                else:
                    if signals[i].red <= 10:
                        if signals[i].red == 0:
                            signals[i].signalText = "GO"
                        else:
                            signals[i].signalText = signals[i].red
                    else:
                        signals[i].signalText = "---"

            # Draw traffic signals
            for i in range(noOfSignals):
                img = self.redSignal
                if i == currentGreen:
                    if currentYellow == 1:
                        img = self.yellowSignal
                    else:
                        img = self.greenSignalImg
                self.screen.blit(img, (signalCoods[i][0] + offset_x, signalCoods[i][1] + offset_y))

            # Draw signal timer and vehicle count
            for i in range(noOfSignals):
                signalText = self.font.render(str(signals[i].signalText), True, self.white, self.black)
                self.screen.blit(signalText, (signalTimerCoods[i][0] + offset_x, signalTimerCoods[i][1] + offset_y))
                displayText = vehicles[directionNumbers[i]]['crossed']
                vehicleCountText = self.font.render(str(displayText), True, self.black, self.white)
                self.screen.blit(vehicleCountText, (vehicleCountCoods[i][0] + offset_x, vehicleCountCoods[i][1] + offset_y))

            # Draw "Time Elapsed" relative to the background
            timeElapsedText = self.font.render(("Time Elapsed: " + str(timeElapsed)), True, self.white, self.black)
            self.screen.blit(timeElapsedText, (1100 + offset_x, 100 + offset_y))

            # Draw improvements (update these methods to accept offset_x, offset_y if needed)
            self.draw_instructions()
            # self.draw_waiting_and_green(offset_x, offset_y)
            self.highlight_active_signal_center(offset_x, offset_y)

            # Display the vehicles
            for vehicle in simulation:
                self.screen.blit(vehicle.currentImage, [vehicle.x + offset_x, vehicle.y + offset_y])
                vehicle.move()
            pygame.display.update()

Main()

  
