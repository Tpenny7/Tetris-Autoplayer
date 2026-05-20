from board import Direction, Rotation, Action, Shape, Block
from random import Random
import time
import random


defaultWeights = {'height': -0.7111156000769714, 'lines': 0.89166229671216209, 'holes': -48.54306617609361, 'bumpiness': -11.104517385462136, 'wells': 0.7753458274872538, 'chp': 2.111848389717179}

class Player:
    def choose_action(self, board):
        raise NotImplementedError
    

class AIPlayer(Player):
    def __init__(self, weights = defaultWeights):
        self.wHeight = weights["height"]     
        self.wLines = weights["lines"]       
        self.wHoles = weights["holes"]   
        self.wBumpiness = weights["bumpiness"]  
        self.wWells = weights["wells"] 
        self.cubicHeightPen = weights["chp"]         
        self.oriScore = 0

    def scoreBoard(self, board, oriScore, printVal):
        W = board.width
        # column heights and holes 
        heights = []
        rowHoleNum = [0 for i in range(board.height)]
        rowFilled = [0 for i in range(board.height)]
        holes = 0
        for x in range(board.width):
            height = 0
            found_block = False
            for y in range(board.height):
                if (x,y) in board.cells:
                    rowFilled[board.height - y -1] += 1
                    if found_block == False:
                        height = board.height - y
                    found_block = True
                elif found_block == True:
                    rowHoleNum[board.height - y - 1] += 1
                    holes += 1
            heights.append(height)
        
        #bumpiness
        bumpiness = 0
        for i in range(len(heights)-1):
            bumpiness += abs(heights[i] - heights[i+1])

        sumHeight = sum(heights)
        maxHeight = max(heights) if heights else 0
        heightPenalty = sum(h*h for h in heights) + self.cubicHeightPen * (maxHeight ** 3)

        holesPenalty = 0
        for r in range(board.height):
            if rowHoleNum[r] == 0:
                continue
            filledFrac = rowFilled[r] / W
            weight = 1.0 + 4 * (filledFrac ** 2)
            holesPenalty += rowHoleNum[r] * weight

        wellScore = 0
        for x in range(W):
            wellTop = 0
            left_h = heights[x-1] if x > 0 else heights[x+1]
            right_h = heights[x+1] if x < W-1 else heights[x-1]
            if left_h > heights[x] and right_h > heights[x]:
                wellTop = max(left_h, right_h)
                wellDepth = wellTop - heights[x]
                totalHoles = sum(rowHoleNum[heights[x]:wellTop])
                totalFilled = sum(rowFilled[heights[x]:wellTop])
                holeRatio = totalHoles/(wellDepth*10-wellDepth)
                filledAvg = totalFilled/wellDepth
                nWellScore = (min(25 * (4**(wellDepth-1)),1600) * 0.3**(totalHoles) * 0.5**(9-totalFilled/wellDepth))
                wellScore = nWellScore if nWellScore > wellScore else wellScore
        
                #depth_reward = well_depth * (well_depth + 1) / 2
                #wellScore += depth_reward * max(0, 50 - (well_depth*10 - sum(rowFilled[heights[x]:well_depth]) + we) * 8)

        score = (self.wHeight * heightPenalty + self.wLines * (board.score - oriScore) * (sumHeight/board.width)/board.width * 5
                + self.wHoles * holesPenalty + self.wBumpiness * bumpiness + self.wWells * wellScore)
        return score

    def rotateTo(self, dir):
        if dir == 0:
            return []
        elif dir == 1:
            return [Rotation.Clockwise]
        elif dir == 2:
            return [Rotation.Clockwise, Rotation.Clockwise]
        elif dir == 3:
            return [Rotation.Anticlockwise]
        
    def buildActions(self, dir, move):
        if dir == None:
            return [Action.Bomb]
        
        actions = []
        actions += self.rotateTo(dir)
        if move < 0:
            for i in range(abs(move)):
                actions.append(Direction.Left)
        else:
            for i in range(move):
                actions.append(Direction.Right)
        actions.append(Direction.Drop)
        return actions
    
    def numOrientation(self, board):
        if board.falling.shape == Shape.I or board.falling.shape ==  Shape.Z or board.falling.shape ==  Shape.S:
            return 2
        elif board.falling.shape == Shape.O:
            return 1
        else:
            return 4
    
    def quickEval(self, board):
        heights = [0] * board.width
        holes = 0
        for x in range(board.width):
            colHeight = 0
            blockFound = False
            for y in range(board.height):
                if (x, y) in board.cells:
                    colHeight = board.height - y
                    blockFound = True
                elif blockFound:
                    holes += 1
            heights[x] = colHeight
        maxHeight = max(heights)
        return maxHeight, holes
            
        
    def expecimax(self, board):
        bestDir, bestMove, _ = self.maxNode(board, depth=0)
        return bestDir, bestMove


    def maxNode(self, board, depth):
        if not board.alive:
            return None, None, float("-inf")

        bestScore = float("-inf")
        bestDir = None
        bestMove = None

        for dir in range(0,self.numOrientation(board)):
            rotated = board.clone()
            for r in self.rotateTo(dir):
                rotated.falling.rotate(r, rotated)

            for x in range(rotated.width - (rotated.falling.right - rotated.falling.left)):
                placed = rotated.clone()

                dx = x - placed.falling.left
                dropped = False

                if dx < 0:
                    for i in range(abs(dx)):
                        if placed.move(Direction.Left):
                            x += (abs(dx) - i)
                            dx = -(i+1)
                            dropped = True
                            break
                elif dx > 0:
                    for i in range(dx):
                        if placed.move(Direction.Right):
                            dx = i+1
                            dropped = True
                            break
                if not dropped:
                    placed.move(Direction.Drop)


                if placed.falling is not None:
                    _, _, score = self.maxNode(placed, depth + 1)

                else:
                    if depth == 0:
                        _, _, score = self.maxNode(placed, depth + 1)
                    elif depth == 1:
                        #score = self.chanceNode(placed, depth + 1)
                        score = self.scoreBoard(placed, self.oriScore, False)
                    elif depth >= 2:
                        score = self.scoreBoard(placed, self.oriScore, False)

                if score > bestScore:
                    bestScore = score
                    bestDir = dir
                    bestMove = dx

        return bestDir, bestMove, bestScore

    def chanceNode(self, board, depth):
        total = 0
        count = 0

        for shape in random.sample(list(Shape)[:-1],5):
            clone = board.clone()
            clone.falling = Block(shape)
            clone.falling.initialize(clone)

            _, _, score = self.maxNode(clone, depth + 1)
            total += score
            count += 1

        return total / count
    

    def choose_action(self, board):
        self.oriScore = board.score
        #self.scoreBoard(board, board.score, True)
        bestDir, bestMove = self.expecimax(board)
        return self.buildActions(bestDir, bestMove)


class RandomPlayer(Player):
    def __init__(self, seed=None):
        self.random = Random(seed)

    def print_board(self, board):
        print("--------")
        for y in range(24):
            s = ""
            for x in range(10):
                if (x,y) in board.cells:
                    s += "#"
                else:
                    s += "."
            print(s, y)
                

            

    def choose_action(self, board):
        self.print_board(board)
        time.sleep(0.5)
        if self.random.random() > 0.97:
            # 3% chance we'll discard or drop a bomb
            return self.random.choice([
                Action.Discard,
                Action.Bomb,
            ])
        else:
            # 97% chance we'll make a normal move
            return self.random.choice([
                Direction.Left,
                Direction.Right,
                Direction.Down,
                Rotation.Anticlockwise,
                Rotation.Clockwise,
            ])


SelectedPlayer = AIPlayer
