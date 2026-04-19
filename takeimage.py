import cv2
import numpy as np

# camera feed
# cam_url = "rtsp://admin:akbarge1@192.168.1.100:554/cam/realmonitor?channel=1&subtype=0"
cam_url = "rtsp://admin:akbarge1@192.168.10.17:554/cam/realmonitor?channel=1&subtype=0"
main_image  = "calibration_image.jpg"
rotate_image = "ccw"
crop_image = "yes"
DEBUG = 'D'
debug_frame = False

# Target image location
Tarea = 0
Ypix  = 0
# image frame
frame = 0


##############################################
#
#  Take Image 
#
##############################################
def getMainImage(camera):
    global frame  # may be we dont need to save the image
    
    if (DEBUG == 'D') & (debug_frame == True):
        frame = cv2.imread(main_image)
        return True
      
    # Open the default camera
    cap = cv2.VideoCapture(camera)

    # Check if the camera is opened successfully
    if not cap.isOpened():
        print("Could not open webcam")
        return False

    # Capture a frame (image)
    ret, frame = cap.read()
    
    # Rotate the image 90 degrees counterclockwise
    if rotate_image == "ccw":
        frame = cv2.rotate(frame,cv2.ROTATE_90_COUNTERCLOCKWISE)  
    
    # Release the camera
    cap.release()

    # Crop image
    if crop_image == "yes":    
        h, w, c = frame.shape
        x1, y1 = int(w*0.45), 0  # top left corner 0.45
        x2, y2 = int(w*0.55), h  # bottom right corner 0.55

        c_width = x2-x1
        c_height = y2-y1
    
        if DEBUG == 'D':
            print("Top left:" + str(x1) + "," + str(y1) + "  Bottom right:" + str(x1) + "," + str(y1))             
            print("Cropped image size:" + str(c_height) + "x" + str(c_width))        
 
        frame = frame[y1:y2,x1:x2] 
        frame = cv2.resize(frame, (c_width,c_height))
    
    # Save the captured frame as backup
    if DEBUG == 'D':
        cv2.imwrite("log_image.jpg", frame)

    return True


##############################################
#
#  Find contours
#
##############################################
def getcontours(image, min_area, max_area):
    py = 0
    area = 0
    # Load the image    
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Use thresholding if the background is uniform   
    _, thresh_image = cv2.threshold(gray, 130, 255, cv2.THRESH_BINARY)
        
    # Find contours, using thresh_image instead of edges
    contours, _ = cv2.findContours(thresh_image, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE) 
    
    # Loop through the contours and look for triangles
    triangle_coords = []  # To store the coordinates of triangles found
    
    for contour in contours:
        # Approximate the contour to a polygon
        epsilon = 0.02 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
    
        x, y, w, h= cv2.boundingRect(approx)
        
        # Check if the contour has three vertices
        if len(approx) == 3:
            area = cv2.contourArea(contour)                        
            if area >= min_area and area <= max_area:                         
                py = y               
                # Get the coordinates of the triangle's vertices
                coords = [tuple(point[0]) for point in approx]
                triangle_coords.append(coords)
        
                # Draw the triangle on the image for visualization                
                cv2.drawContours(image, [approx], -1, (0, 255, 0), 3)

    if DEBUG == "D":
        if crop_image == "yes":
            # Show the image with detected triangles
            cv2.namedWindow('Detected Triangles', cv2.WINDOW_NORMAL)
            # Resize the window to the desired dimensions
            cv2.resizeWindow('Detected Triangles', 20, 800) 
        cv2.imshow('Detected Triangles', image)
        cv2.waitKey(1000)
        cv2.destroyAllWindows()

    # Print coordinates of triangles
    for i, coords in enumerate(triangle_coords):
        print(f"Triangle {i+1} coordinates: {coords}")
        
        
    return area, py    



##############################################
#
#  main function 
#
##############################################
# Get backgorund image
while True:
    if getMainImage(cam_url) == False:
        print("Failed to capture image, aborting.")
        exit()
        
    # image = cv2.imread(main_image)
    # find triangular target    
    Tarea, Ypix = getcontours(frame,300,3000)
    print("Area:" + str(Tarea) + " Y:" + str(Ypix))
