import cv2
import sys
import os
import subprocess
import time
import argparse
from pathlib import Path
import numpy as np
import json
import socket


#######################################################################################
# Description: Find a triangular target and report an estimagted location. The script
#              can be extented to other shapes other than triangles.
#              Update revision on config.json file as: ScriptRev.ConfigRev (2.2)
# 
# History: Rev 2.2
#
#       - Added posix to be compatible Win and Linux
#       - Cropped image to make process faster
#       - Use JSON file for configuration
#       - Communicate result via UDP
#       - Use countour finder instead of image finding
#       - JSON file used to enter slope m and const b variables for fit line
#       - Try all the threshold values provided in the list in the JSON file.
#
#  Calibration: Camera is placed 9ft high and 8ft away from the story post.
#       - Camera setting: All Defaults with 270deg flip and 2688x1520 resolution, 
#       - Camera setting: Day/Night->B/W (optional). Contrast set to 75%
#       - OpenCV Setting: "thresholds": 50 to 130 depending on lighting conditions.
#       - OpenCV Setting: "mid_target_area1/2": filter out unwanted objects by size.
#       - How to minimize noise (identifying unwanted objects): modify min/max_target_area
#       - How to improve detection, select a better threshold number for lighting conditions.
#
#  Usage:
#        python .\pFinder.py -h (see help for explanation)
#        python .\pFinder.py -d N (Optional for debug level)
#######################################################################################

##############################################
# Globals
##############################################
# Calibration zero vertical point
PPI             = 0.00   # Callibrated Pixels-Per-Inch = Pix-in-picture/Inch-real-life
top_pix         = 0
bottom_pix      = 0
h_err_const     = 0.00
slope_m         = 0.00
slope_b         = 0.00
l_crop_per      = 0
r_crop_per      = 0
cal_inch        = 0
thresholds      = []
attempts        = 0
rotate_image    = "no"
crop_image      = "no"
cam_lenses      = 1
broadcast       = "yes"
udp_prefix      = "$"
only_triangle   = "no"
imshow_timer    = 0
# Target image location
Tarea           = 0
Ypix            = 0 
# over night test variables
loop_cnt        = 0
fail_cnt        = 0
rel_run         = "no"

# Replace with your IP camera's stream URL
# AMCREST Camera, can read from JSON file as well
ac_rtsp0_url = "rtsp://admin:akbarge1@192.168.10.17:554/cam/realmonitor?channel=1&subtype=0"
ac_rtsp1_url = "rtsp://admin:akbarge1@192.168.10.17:554/cam/realmonitor?channel=1&subtype=1"
ac_rtsp2_url = "rtsp://admin:akbarge1@192.168.10.17:554/cam/realmonitor?channel=1&subtype=2"
# ANDROID Camera
an_http_url  = "http://AKB:mybarge@1192.168.10.17:8080/video"
# USB Attached camera
cam_url = 0

# Script.config revision
revision = 0

# Image settings
debug_frame = "log_image.jpg"
use_saved_img = False
# target
w  = 0
h  = 0
# time
t0 = 0
t1 = 0
# Filter targets by size
min_area = 0
max_area = 0

# System
debug_lvl = 0
os_name   = os.name

# Networking
# IP to send Target Height
target_ip   = "192.0.0.0"
target_port = 0


##############################################
#
#  Get environment variables 
#
##############################################
# Pick up terminal paramters
parser = argparse.ArgumentParser(description="Use config.json for setup.")
parser.add_argument("-d", type=str, default="-", help="Debug level 1:text, 2-5:visual")
args = parser.parse_args()
debug_lvl = args.d

##############################################
#
#  Take Image 
#  Return: image frame
#
##############################################
def getMainImage(camera):
    global l_crop_per
    global r_crop_per
    frame = None
    
    if (debug_lvl >= '1') & (use_saved_img == "yes"):
        frame = cv2.imread(debug_frame)
        return frame 
      
    # Open the default camera
    cap = cv2.VideoCapture(camera)

    # Check if the camera is opened successfully
    if not cap.isOpened():
        print("Could not open webcam")
        return frame

    # Capture a frame (image)
    ret, frame = cap.read()
    
    # Rotate the image 90 degrees counterclockwise
    if rotate_image == "ccw":
        frame = cv2.rotate(frame,cv2.ROTATE_90_COUNTERCLOCKWISE)  
    if rotate_image == "cw":    
        frame = cv2.rotate(frame,cv2.ROTATE_90_CLOCKWISE)  
    
    # Release the camera
    cap.release()

    # Crop image
    lcp = float(l_crop_per/100)
    rcp = float(r_crop_per/100)
    if crop_image == "yes":    
        h, w, c = frame.shape
        x1, y1 = int(w*lcp), 0  # top left corner
        x2, y2 = int(w*rcp), h  # bottom right corner

        c_width = x2-x1
        c_height = y2-y1
    
        if debug_lvl >= '4':           
            print("Cropped image size  H:" + str(c_height) + " W:" + str(c_width))        
 
        frame = frame[y1:y2,x1:x2] 
        frame = cv2.resize(frame, (c_width,c_height))
    
    # Save the captured frame as backup
    if debug_lvl >= '3':
        cv2.imwrite(debug_frame, frame)

    return frame


##############################################
#
#  Find contours
#
##############################################
def getcontours(threshold, image, min_area, max_area):
    y = 0
    py = 0
    area = 0
    target_area = 0

    # Load the image    
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Use thresholding if the background is uniform
    # threshold is the level of white washed a black and white image gets,  
    # the higher the threshold the darker the image gets, 50 is good for low light
    # maxvalue is the white level in the white part of a black and white image after
    # thresholding, 255 is all white.
    ret, thresh_image = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    
    if debug_lvl >= '4':   
        imageViewer(thresh_image)
    
    # Find contours, using thresh_image instead of edges
    # lower threshold means more white washed image with removed noise but also removed details
    contours, _ = cv2.findContours(thresh_image, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE) 
    
    # Loop through the contours and look for triangles    
    if only_triangle == "yes":
        triangle_coords  = []  # To store the coordinates of triangles found    
    else:    
        shape_coords = []
    
    for contour in contours:
        # Approximate the contour to a polygon
        epsilon = 0.02 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
    
        x, y, w, h= cv2.boundingRect(approx)
                
        # Check if the contour has three vertices
        if only_triangle == "yes":
            if len(approx) == 3:
                area = cv2.contourArea(contour) 
                if debug_lvl >= '4':
                    print("Triangle Area:" + str(area) + " Th:" + str(threshold))
                if area >= min_area and area <= max_area and y <= abs_bottom and y >= abs_top:                         
                    py = y
                    target_area = area
                    # Get the coordinates of the triangle's vertices
                    coords = [tuple(point[0]) for point in approx]
                    triangle_coords.append(coords)
        
                    # Draw the triangle on the image for visualization                
                    cv2.drawContours(image, [approx], -1, (0, 255, 0), -1)
        else:
            # Finding a square/rectangle            
            if len(approx) == 4: 
                area = cv2.contourArea(contour) 
                if debug_lvl >= '4':
                    print("Quadilateral Area:" + str(area) + " Th:" + str(threshold))
                if area >= min_area and area <= max_area and y <= abs_bottom and y >= abs_top:                       
                    py = y
                    target_area = area
                    # Get the coordinates of the rectangle vertices
                    coords = [tuple(point[0]) for point in approx]
                    shape_coords.append(coords)
        
                    # Draw the shape on the image for visualization                
                    cv2.drawContours(image, [approx], -1, (0, 255, 0), -1)
        
        
    # Print coordinates of triangles
    if debug_lvl >= '5':
        if only_triangle == "yes":
            for i, coords in enumerate(triangle_coords):
                print(f"Triangle {i+1} coordinates: {coords}")
        else:        
            for i, coords in enumerate(shape_coords):
                print(f"Quadilateral {i+1} coordinates: {coords}")
        
    return target_area, py    
    
    
###############################################
#
#  Calulate story pole height 
#  This needs to be calculated to generate a
#  line formula h = mx+b
#
###############################################
def calcPoleHeight(pixy):
    global PPI
    global slope_m
    global slope_b
    global h_err_const
    inchy = 0.0
    adPPI = 0.0
    ePPI = 0.0
       
    # height estimation based on best fit line
    # y = mx + b  
    calc_h = (float(slope_m)*float(pixy))+float(slope_b)
    #print("calc_h:" + str(calc_h))
    
    # get deployed measurment:
    meas_h = ((abs(float(pixy))-abs(float(top_pix))))/(float(PPI))    
    #print("meas_h:" + str(meas_h))
    
    # get difference between real life and calculated estimation
    delta_h = float(meas_h) - float(calc_h)
    #print("delta_h:" + str(delta_h))
    
    # estimate a PPI error with respect to theoretical calculation calc_h
    if meas_h == 0:
        meas_h = 1
    ePPI = delta_h/meas_h
    #print("Error %:" + str(ePPI))
    
    # apply estimated PPI error and subtract it from mesured PPI
    adPPI = float(PPI) + (float(PPI)*float(ePPI))
    
    PPI = "{:.2f}".format(float(PPI))
    adPPI = "{:.2f}".format(float(adPPI))
    
    if debug_lvl >= '1':  
        print("Theoretical PPI:" + str(PPI) + ", Adjusted PPI:" + str(adPPI))

    # Final calculated value uses adPPI and err_const 
    if float(adPPI) > 0:
        inchy = ((abs(float(pixy))-abs(float(top_pix))))/(float(adPPI))    
        inchy = inchy + h_err_const 
        
    return inchy


###############################################
#
#  Send pole height to another computer or write 
#  it to a file.
#
###############################################
def sendUDPmsg(data, ip, port):
    # Send message to desired IP using UDP
    #json_data = {
    #    "id"  : 1,
    #    "name": "$ph",    
    #    "data": data
    #}

    # Convert JSON data to a string and then to bytes
    #message = json.dumps(json_data).encode('utf-8')

    data = "$ph:" + str(data)
    data = data.encode('utf-8') 

    # Create a UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # Enable broadcasting mode if needed
    last_octet = ip.split('.')[-1]
    if last_octet == 255: 
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1) 
        
    try:
        # Send the message
        sock.sendto(data, (target_ip, target_port))
    finally:
        sock.close()

    # Close the socket
    sock.close()



###############################################
#
#  Read system-wide config parameters from JSON
#
###############################################
def readConfigParams():
    global revision
    global top_pix
    global bottom_pix
    global abs_top
    global abs_bottom
    global cal_inch
    global min_area
    global max_area
    global location_tests
    global l_crop_per
    global r_crop_per
    global PPI
    global h_err_const
    global cam_url
    global target_ip
    global target_port
    global rotate_image
    global crop_image
    global cam_lenses
    global broadcast
    global use_saved_img 
    global thresholds
    global attempts
    global rel_run
    global only_triangle
    global imshow_timer
    global slope_m
    global slope_b
    
    # Open the JSON file and read its content
    with open('config.json', 'r') as file:
        data = json.load(file)

    revision = data['revision']
    top_pix  = data['top_pix']
    bottom_pix  = data['bottom_pix']
    cal_inch = data['calibration_in']  
    min_area = data['mid_target_area1']    
    max_area = data['mid_target_area2']
    location_tests = data['location_tests']
    thresholds = data['thresholds']   
    attempts = data['tries_per_shot']
    h_err_const = data['h_err_const']
    rotate_image = data['rotate_ccw']
    crop_image = data['crop_image']
    cam_url = data['cam_url']    
    target_ip = data['dest_ip']
    target_port = data['dest_port']
    broadcast = data['broadcast']
    use_saved_img = data['use_saved_img']
    rel_run = data['reliability_run']
    only_triangle = data['only_triangle']
    imshow_timer = data["imshow_timer"]
    abs_top =  data['abs_top']
    abs_bottom = data['abs_bottom']
    # slope line variables
    slope_m = data['slope_m']
    slope_b = data['slope_b']
    l_crop_per = data['left_crop_per']
    r_crop_per = data['right_crop_per']
    
    imshow_timer = int(imshow_timer)
   
    # Theorteical PPI calculation
    PPI = float(bottom_pix - top_pix)/float(cal_inch)
    # Access the data
    if debug_lvl >= '1':
        print(data)
        print("\n")


###############################################
#
#  Monitor printing
#
###############################################
def printStatus(inchy):    
    # debug printing to screen
    inchy = "{:.2f}".format(inchy)
    t1 = time.time() - t0
        
    latency = "{:.2f}".format(t1)    
    print("==================================> (" + str(latency) + "s) Story Pole is " + str(inchy) + " Inch(s) lower.\n")


###############################################
#
#  Reliability Run 
#
###############################################
def runRelTest(Tarea):
    global loop_cnt
    global fail_cnt

    loop_cnt = loop_cnt + 1
    if Tarea == 0:
       fail_cnt = fail_cnt + 1
        
    print("==================================> Test running, failure rate:" + str(fail_cnt) + "/" + str(loop_cnt))


###############################################
#
#  Main
#
###############################################
def main():
    global PPI    
    data = 0
    Tarea = 0
    Ypix  = 0
    image = None
    
    if not hasattr(main, "last_data"):
        main.last_data = 0  # Initialize static variable
        
    if not hasattr(main, "location_updates"):
        main.location_updates = 0   # count up to 5 errors    
    
    # Get an image and crop it
    image = getMainImage(cam_url)
    
    # try a few thresholds a few times.
    if image.any():
        for threshold in thresholds:
            for i in range(attempts):
                Tarea, Ypix = getcontours(threshold, image, min_area, max_area)                
                if Tarea != 0 and Ypix != 0:
                    break
            if Tarea != 0 and Ypix != 0:
                break
    else:        
        print("Failed to capture image, aborting.")
        exit()
                          
    # calculate pole hight based on pixel location   
    data = calcPoleHeight(Ypix)  

    # discard captured noise - shapes farther than 20" from last location,
    # unless can validate 5 times the new position is valid.
    if ((data < (main.last_data - 20) or data > (main.last_data + 20)) and
        main.location_updates < location_tests):
        data = main.last_data
        main.location_updates += 1
        print("Location update:" + str(main.location_updates)) 
    else:    
        main.last_data = data 
        main.location_updates = 0        
    
    if debug_lvl >= '1':  
        print("Target location:" + str(Ypix) + " Area:" + str(Tarea))

    # Reliability run/test
    if debug_lvl >= '4' and rel_run == "yes":    
        runRelTest(Tarea)      
    
    # Print runtime status
    printStatus(data)
    
    # Save resulting data
    # total_height = float(total_height)    
    if  broadcast == "yes":
        if data >= 0:
            sendUDPmsg(data, target_ip, target_port)
    
    if debug_lvl >= '2':
        imageViewer(image)    

                
############################################## 
# Image Viewer
############################################## 
def imageViewer(image):
    global imshow_timer
    
    # Show the image with detected triangles    
    cv2.namedWindow('Detected Shapes', cv2.WINDOW_NORMAL)
    # Resize the window to the desired dimensions
    cv2.resizeWindow('Detected Shapes', 100, 800) 
    cv2.imshow('Detected Shapes', image)
    cv2.waitKey(imshow_timer)
    cv2.destroyAllWindows()
        
        
############################################## 
# Main function runner   
############################################## 

# get config data from JSON file
readConfigParams() 
print("           *************************");
print("           *** spFinder Rev: " + str(revision) + " ***");
print("           ************************* \n");

# run the application
while True:
    t0 = time.time() 
    main() 
    
    if cv2.waitKey(2) & 0xFF == ord('q'):
        break
    