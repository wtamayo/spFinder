# Story-pole
OpenCV/Python script, the script identifies a specific pattern (Triangles in this case) 
on top of the story pole and based on the location in the image estimates the current height of the 
story pole.

The target image is a white triangle with black background, the target can be printed on a regular 8.5"x11" 
sheet. The triangle itself is about 6" short vertices and 9" larger vertice. The triangle should have at least 
2" of black space at the top and 2" of black space at the bottom, on the sides it should have at least 1"
of black space. The black space helps because the image looks more narrow when is at the very top or very bottom.

How to use: 
python spFinder.py 
python spFinder.py -d N 
N is the debug level, level 1 has minimum data, level 5 as most data and images. level 4 has assential data,
image under threshold process and final image with identified target.

Calibration:
1- start with the story pole fully extended and save the pixel location at top_pix.
2- move the story pole 10 inches down and save the distance traveled and the corresponding pixel location.
3- repeat step 2 until the story pole is fully retracted. Save the distance vs. pixels in a spreadsheet.
4- set the story pole fully retracted and save the pixel location at bottom_pix.
5- save the distance in inches from the location where the pole is fully extended to fully detracted in 
   calibration_in. The script will use (bottom_pix-top_pix)/calibration_in to calculate the PPI.
6- plot the distance vs pixel locations from step 2/3 and get the best-fit-line formula h = mx+b 
7- set slope_m = m and slope_b = b
8- save the values in the JSON file and run the script.
9- if the camera produces a linear error, enter the fudge factor at h_err_const.
10-if the script is detected noise (unwanted triangles or shapes) use min_target_area and max_target_area
   to filter out unwanted targets.


What is in an image frame:
                                   IMAGE
                         _______________________________
                        |                               |
                        |                               |
abs_top ------------>   |                               |
                        |                               |
top_pix------------->   |            /\                 |
                        |           /__\                |
                        |                               |
                        |                               |
                        |                               |
                        |                               |
bottom_pix---------->   |            /\                 |
                        |           /__\                |
                        |                               |
                        |                               |
abs_bottom --------->   |                               |
                        |                               |
                        |_______________________________|


	"abs_top": 100
     This is a pixel number, the script will not capture targets above this pixel location.

	"top_pix": 212
     This is a pixel number, this is the Y location of the target when it is at the top, 
	 this number is used to calibrate the PPI (pixels per inch)

	"bottom_pix": 2525
	 This is a pixel number, this is the Y location of the target when it is at the bottom, 
	 this number is used to calibrate the PPI (pixels per inch)

	"abs_bottom": 2600
     This is a pixel number, the script will not capture targets bellow this pixel location

	"min_target_area": 1000
     This is the area of the located shapes. The script will not capture triangles with area
	 smaller than this number. The area of the identified targets is available in debug mode.

	"max_target_area": 3500
     This is the area of the located shapes. The script will not capture triangles with area
	 larger than this number. The area of the identified targets is available in debug mode.

	"calibration_in": 210
    This is a number of inches, this is the distance between the targets when the pole it at
    the max top and at the max bottom.

	"h_err_const": -2
     This is a fudge factor that can be added to the final pole height if the error produced
	 by the camera is linear.

	"slope_m": 0.0875
	"slope_b": -20.6
     These are the slope "m" and constant "b" of a line formula. the formula h = mx+b is the 
	 formula for the best-fit-line for the plotted calibration points in a pixel vs distance
	 plot.

	"thresholds": [65,80,100,130,150,200]
     The user enters a list of threshold that are most probable to work with the installation
	 at different light conditions. The recommented numbers are given.

	"tries_per_shot": 1
     How many time to process the same frame at a single given threshold from the array
	 thresholds

	"left_crop_per": 40
	 percentage to crop the image from the left.

	"right_crop_per": 60
     percentage to crop the image from the right.

	"only_triangle":"yes"
	 Detect only triangles (yes) or detect other shapes (no).

	"crop_image":   "yes"
     Crop the original image before processing

	"rotate_ccw": "no"
	 Rotate the original image before processing

	"use_saved_img": "no"
     Use an image on disk named log_image.jpg instead of an image taken from the camera. use when
	 the camera is not accesible.

	"reliability_run":"no"
     Run a reliability test to log failures per iterations

	"cam_url": "rtsp://admin:akbarge1@192.168.1.100:554/cam/realmonitor?channel=1&subtype=0"
     The URL where the video stream is located

	"dest_ip": "192.168.1.255"
	"dest_port": 10
     The IP and port where to send the pole height location

	"broadcast": "yes"
	 Send the data to the network using the defined IP/Port.

	"imshow_timer": 1000
	 Time to show the pop up window with the camera image in ms. Set to '0' to require the use to 
	 push the ESC key to close the image window. Used for debugging only.
