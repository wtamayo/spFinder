import cv2
import sys
import os
import subprocess
import time
import numpy as np

##############################################   
# Globals
##############################################
# Replace with your IP camera stream URL (RTSP or HTTP stream URL)
# Replace with your IP camera's stream URL
# rtsp_url = "rtsp://admin:akbarge1@192.168.1.100:554/cam/realmonitor?channel=1&subtype=0"
rtsp_url = "rtsp://admin:akbarge1@192.168.10.17:554/cam/realmonitor?channel=1&subtype=0"
http_url = "http://AKB:mybarge@10.0.0.56:8080/video"
usb_cam = 0
cam = rtsp_url

production = "debug"
threshold = 0.67
bright = 50
contrast = 50
file_name = 0

# determine execution type
if len(sys.argv) > 1:
    file_name = sys.argv[1]
else:
    print("Usage: takeone.py filename.jpg for picture taking")
    print("       takeone.py -v for video stream")
    exit()
    
##############################################
#
#  Take Image 
#
##############################################
def takeFrame(fname, cam):
    os_name = os.name 
    
    # Open the default camera
    cap = cv2.VideoCapture(cam)
    
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)  # Increase buffer size

    # Check if the camera is opened successfully
    if not cap.isOpened():
        print("Could not open webcam")
        exit()

    # Capture a frame
    ret, frame = cap.read()
    
    # Rotate the image 90 degrees counterclockwise
    #frame = cv2.rotate(frame,cv2.ROTATE_90_COUNTERCLOCKWISE) 

    if ret:
        # Save the captured frame to a file
        cv2.imwrite(fname, frame)
        print("Image captured and saved as " + fname)
    else:
        print("Failed to capture image")

    # Release the camera
    cap.release()

###############################################
#
#  Show Image 
#
###############################################
def showImage(fname="spole.jpg"):
    # Step 1: Read the main image and template image
    main_image = cv2.imread(fname)

    # Step 7: Display the result - comment out imshow to prevent window popup
    cv2.imshow('Picture Taken', main_image)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


###############################################
#
#  Detect changes in video frames 
#
###############################################
def motionDetect(cam):
    # Initialize video capture from the IP camera
    cap = cv2.VideoCapture(cam)

    # Check if the connection was successful
    if not cap.isOpened():
        print("Error: Unable to access IP camera")
        exit()

    # Initialize variables for motion detection
    first_frame = None

    while True:
        # Read the current frame from the camera
        ret, frame = cap.read()
    
        if not ret:
            print("Failed to grab frame, exiting...")
            break

        # Convert the frame to grayscale (required for motion detection)
        gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Apply Gaussian blur to the grayscale frame (to reduce noise and improve detection)
        gray_frame = cv2.GaussianBlur(gray_frame, (21, 21), 0)

        # Set the first frame for motion detection
        if first_frame is None:
            first_frame = gray_frame
            continue

        # Compute the absolute difference between the current frame and the first frame
        frame_delta = cv2.absdiff(first_frame, gray_frame)

        # Threshold the delta image to obtain a binary image
        thresh = cv2.threshold(frame_delta, 25, 255, cv2.THRESH_BINARY)[1]

        # Dilate the thresholded image to fill in holes, then find contours
        thresh = cv2.dilate(thresh, None, iterations=2)
        contours, _ = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Draw bounding boxes around motion regions
        for contour in contours:
            if cv2.contourArea(contour) < 500:
                # Ignore small movements
                continue
            (x, y, w, h) = cv2.boundingRect(contour)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Display the current frame and the thresholded frame for motion detection
        cv2.imshow("IP Camera Feed", frame)
        cv2.imshow("Threshold", thresh)

        # Press 'q' to quit the video stream
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        # Release the video capture and close windows
        cap.release()
        cv2.destroyAllWindows()



###############################################
#
#  Open Video Stream
#
###############################################
def streamVideo(cam):
    # Replace this with your actual IP camera stream URL (e.g., RTSP or HTTP)
    # ip_camera_url = "rtsp://username:password@<camera-ip>:<port>/stream"

    # Initialize video capture object
    cap = cv2.VideoCapture(cam)

    # Check if the connection was successful
    if not cap.isOpened():
        print("Error: Could not open video stream from IP camera")
        exit()

    # Loop to continuously capture frames
    while True:
        # Capture frame-by-frame
        ret, frame = cap.read()
        
        # Rotate the image 90 degrees counterclockwise
        frame = cv2.rotate(frame,cv2.ROTATE_90_COUNTERCLOCKWISE) 
    
        # If frame reading was not successful, break the loop
        if not ret:
            print("Failed to grab frame")
            break

        # Display the resulting frame
        cv2.imshow('IP Camera Stream', frame)

        # Press 'q' to exit the video stream
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # When everything is done, release the capture object and close the windows
    cap.release()
    cv2.destroyAllWindows()


###############################################
#
#  Main 
#
###############################################

if file_name == "-v":
    streamVideo(cam)
    #motionDetect(cam)
else:    
    takeFrame(file_name, cam)
    showImage(file_name)

exit()
