import os
import json
import sys
import time

# Debug paths before setting
print("Initial sys.path:", sys.path)

# Modify the import paths to avoid the NumPy source directory issue
# The directories should match the structure used in AWS Lambda layers
sys.path.append('/opt/python')
sys.path.append('/opt/python/lib/python3.10/site-packages')
sys.path.append('/opt/numpy')
sys.path.append('/opt/numpy/python/lib/python3.10/site-packages')
sys.path.append('/opt/pillow')
sys.path.append('/opt/pillow/python/lib/python3.10/site-packages')
sys.path.append('/opt/opencv')
sys.path.append('/opt/opencv/python/lib/python3.10/site-packages')

# Print paths after setting
print("Updated sys.path:", sys.path)

# Try importing boto3 first as it's usually part of Lambda runtime
try:
    import boto3
    print("Successfully imported boto3")
except ImportError as e:
    print(f"Error importing boto3: {e}")

# Try importing PIL modules explicitly
try:
    from PIL import Image, ImageDraw, ImageFont
    print("Successfully imported PIL modules")
except ImportError as e:
    print(f"Error importing PIL: {e}")
    # List the contents of the PIL directory to debug
    try:
        print("Looking for PIL in paths...")
        for path in sys.path:
            if os.path.exists(path):
                print(f"Contents of {path}:")
                print(os.listdir(path))
                if 'PIL' in os.listdir(path) or 'Pillow' in os.listdir(path):
                    print(f"Found PIL/Pillow in {path}")
    except Exception as e:
        print(f"Error listing directories: {e}")

# Try importing numpy and cv2 similarly
try:
    import numpy as np
    print("Successfully imported numpy")
except ImportError as e:
    print(f"Error importing numpy: {e}")

try:
    import cv2
    print("Successfully imported cv2")
except ImportError as e:
    print(f"Error importing cv2: {e}")

# Explicitly defined paths for Roboto folder and logo
ROBOTO_FONT_FOLDER = '/opt/fonts/Roboto'
LOGO_PATH = '/opt/assets/ic_app_icon_transparent_for_black_bg.png'

# Initialize the S3 client
s3_client = boto3.client('s3')

def load_roboto_font(weight='Regular', size=20):
    """
    Load Roboto font from a specified folder
    
    Args:
        weight (str): Font weight (Light, Regular, Medium, Bold, etc.)
        size (int): Font size in pixels
    
    Returns:
        ImageFont: Loaded font object
    """
    try:
        # Specific path for Roboto static fonts
        font_path = os.path.join(ROBOTO_FONT_FOLDER, 'static', f'Roboto-{weight}.ttf')
        
        # Check if the specific font file exists
        if not os.path.exists(font_path):
            # Fallback to searching in static folder
            static_folder = os.path.join(ROBOTO_FONT_FOLDER, 'static')
            for filename in os.listdir(static_folder):
                if filename.endswith('.ttf'):
                    font_path = os.path.join(static_folder, filename)
                    break
        
        # Raise error if no font found
        if not os.path.exists(font_path):
            raise FileNotFoundError(f"No Roboto font found in {ROBOTO_FONT_FOLDER}")
        
        # Load the font
        return ImageFont.truetype(font_path, size)
    
    except Exception as e:
        print(f"Error loading Roboto font: {str(e)}")
        # Fallback to default font if custom font fails
        return None

def add_text_watermark(frame, username, opacity=0.5):
    """
    Add text watermark with logo at right-center of the video
    
    Args:
        frame (numpy.ndarray): Input video frame
        username (str): Username to be added as watermark
        opacity (float, optional): Opacity of the watermark
    
    Returns:
        numpy.ndarray: Frame with watermark
    """
    # Create a copy of the frame to modify
    watermarked_frame = frame.copy()
    height, width = frame.shape[:2]
    
    # Convert OpenCV frame to PIL Image for text rendering
    pil_frame = Image.fromarray(cv2.cvtColor(watermarked_frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_frame, 'RGBA')
    
    # Load Roboto fonts with reduced size for both @ and username
    at_font = load_roboto_font(weight='Medium', size=int(height * 0.015))
    username_font = load_roboto_font(weight='Medium', size=int(height * 0.015))
    
    # Add logo if exists
    logo_height = 0
    try:
        if os.path.exists(LOGO_PATH):
            # Read logo
            logo = Image.open(LOGO_PATH)
            
            # Resize logo to fit frame width (30% of frame width)
            logo_width = int(width * 0.3)
            logo_aspect = logo.width / logo.height
            logo_height = int(logo_width / logo_aspect)
            logo_resized = logo.resize((logo_width, logo_height), Image.LANCZOS)
            
            # Calculate right-center position
            x_offset = width - logo_width - 20
            y_offset = int((height - logo_height) / 2) - 20  # Slightly above center
            
            # Paste logo with transparency
            pil_frame.paste(logo_resized, (x_offset, y_offset), logo_resized)
    except Exception as e:
        print(f"Error adding logo: {str(e)}")
    
    # Add username text watermark
    if username and at_font and username_font:
        # Prepare username with @ symbol
        display_username = f"@{username}"
        
        # Text colors
        text_color = (255, 255, 255, 220)  # White with slight transparency
        shadow_color = (0, 0, 0, 100)  # Black shadow
        
        # Calculate text sizes
        at_symbol = '@'
        at_bbox = draw.textbbox((0, 0), at_symbol, font=at_font)
        at_width = at_bbox[2] - at_bbox[0]
        at_height = at_bbox[3] - at_bbox[1]
        
        username_bbox = draw.textbbox((0, 0), username, font=username_font)
        username_width = username_bbox[2] - username_bbox[0]
        username_height = username_bbox[3] - username_bbox[1]
        
        # Calculate total text width and positioning
        total_text_width = at_width + username_width
        text_x = width - total_text_width - 20
        text_y = int((height - logo_height) / 2) + logo_height + 5
        
        # Add shadow/outline for better readability
        shadow_offsets = [(1,1), (-1,-1), (1,-1), (-1,1)]
        for dx, dy in shadow_offsets:
            # @ symbol shadow
            draw.text((text_x+dx, text_y+dy), at_symbol, font=at_font, fill=shadow_color)
            # Username shadow
            draw.text((text_x+at_width+dx, text_y+dy), username, font=username_font, fill=shadow_color)
        
        # Draw main text
        # @ symbol
        draw.text((text_x, text_y), at_symbol, font=at_font, fill=text_color)
        # Username
        draw.text((text_x+at_width, text_y), username, font=username_font, fill=text_color)
    
    # Convert back to OpenCV format
    watermarked_frame = cv2.cvtColor(np.array(pil_frame), cv2.COLOR_RGB2BGR)
    
    return watermarked_frame

def process_video_with_watermark(input_video, output_video, username):
    """
    Add watermark to entire video
    
    Args:
        input_video (str): Path to input video
        output_video (str): Path to output video
        username (str): Username for watermark
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Open input video
        cap = cv2.VideoCapture(input_video)
        if not cap.isOpened():
            print("Error: Could not open input video")
            return False
        
        # Get video properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Configure video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_video, fourcc, fps, (width, height))
        
        # Process frames
        frame_count = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Add watermark
            watermarked_frame = add_text_watermark(frame, username)
            
            # Write frame
            out.write(watermarked_frame)
            
            frame_count += 1
            # Optional: print progress
            if frame_count % 30 == 0:
                print(f"Processed {frame_count}/{total_frames} frames")
        
        # Release resources
        cap.release()
        out.release()
        
        return True
    except Exception as e:
        print(f"Error processing video: {str(e)}")
        return False

def upload_video_to_s3(local_video_path, bucket_name, s3_key):
    """
    Upload processed video to S3
    
    Args:
        local_video_path (str): Path to local video file
        bucket_name (str): S3 bucket name
        s3_key (str): S3 key for the uploaded video
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        s3_client.upload_file(local_video_path, bucket_name, s3_key)
        print(f"Successfully uploaded watermarked video to s3://{bucket_name}/{s3_key}")
        return True
    except Exception as e:
        print(f"Failed to upload watermarked video to S3: {str(e)}")
        return False

def lambda_handler(event, context):
    """
    Lambda handler for video watermarking
    
    Args:
        event (dict): Lambda event containing bucket_name, s3_key, username
        context (object): Lambda context object
    
    Returns:
        dict: Response with status and details
    """
    start_time = time.time()
    
    try:
        print("Starting lambda_handler")
        # Print system paths for debugging
        print(f"System paths: {sys.path}")
        
        # Parse input JSON
        bucket_name = event.get('bucket_name')
        s3_key = event.get('s3_key')
        username = event.get('username', 'Anonymous')
        
        print(f"Received parameters: bucket={bucket_name}, key={s3_key}, username={username}")
        
        # Validate inputs
        if not bucket_name or not s3_key:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Missing bucket_name or s3_key in the input'})
            }
        
        # Temporary paths
        input_video_path = '/tmp/input_video.mp4'
        output_video_path = '/tmp/watermarked_video.mp4'
        
        # Download video from S3
        print(f"Downloading video from S3: {bucket_name}/{s3_key}")
        s3_client.download_file(bucket_name, s3_key, input_video_path)
        
        # Process video with watermark
        print(f"Processing video with watermark for user: {username}")
        success = process_video_with_watermark(input_video_path, output_video_path, username)
        
        if not success:
            return {
                'statusCode': 500,
                'body': json.dumps({'error': 'Failed to process video watermark'})
            }
        
        # Generate new S3 key for watermarked video
        watermarked_s3_key = f"{os.path.splitext(s3_key)[0]}_watermarked.mp4"
        
        # Upload watermarked video back to S3
        print(f"Uploading watermarked video to S3: {bucket_name}/{watermarked_s3_key}")
        upload_success = upload_video_to_s3(output_video_path, bucket_name, watermarked_s3_key)
        
        # Calculate execution time
        execution_time = time.time() - start_time
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Video watermarked successfully',
                'watermarked_s3_key': watermarked_s3_key,
                'execution_time': execution_time,
                'logo_included': os.path.exists(LOGO_PATH)
            })
        }
    
    except Exception as e:
        print(f"Error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
    finally:
        # Cleanup temporary files
        for temp_file in ['/tmp/input_video.mp4', '/tmp/watermarked_video.mp4']:
            if os.path.exists(temp_file):
                os.remove(temp_file)

# For local testing
if __name__ == "__main__":
    # Local testing parameters
    local_video_path = '/path/to/input/video.mp4'  # Replace with your input video path
    output_video_path = 'watermarked_video.mp4'
    username = 'testuser123'
    
    # Perform local watermarking
    success = process_video_with_watermark(
        local_video_path, 
        output_video_path, 
        username
    )
    
    if success:
        print(f"Watermarked video saved to {output_video_path}")
    else:
        print("Failed to watermark video")
        
        
  