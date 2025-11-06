import asyncio
import os
from youtube_transcript_api import YouTubeTranscriptApi
from agents import Agent, Runner, WebSearchTool, function_tool, ItemHelpers, trace
from openai import OpenAI
from dotenv import load_dotenv
from dataclasses import dataclass
from typing import List, Optional



load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)


# Generate social media content from transcript
@function_tool
def generate_content(video_transcript: str, social_media_platform: str) -> str:
    try:
       print(f"Generating content for {social_media_platform}...")

       #initialize  openai client
       client = OpenAI(api_key=OPENAI_API_KEY)

       #generate content
       response = client.responses.create(
           model="gpt-4o",
           input=[
              {"role": "user", "content": f"Here is a new video transcript:\n{video_transcript}\n\n"
                                        f"Generate a social media post on my {social_media_platform} based on my provided video transcript.\n"}
           ], max_output_tokens=2500)
       
       return response.output_text
    
    except Exception as e:
        return f"Error fetching transcript: {str(e)}"
    
# 
# Define the agent
#
@dataclass
class Post:
    platform: str
    content: str


content_writer_agent = Agent(
    name="Content Writer Agent",
    instructions="""You are a talented content writer who writes engaging, humorous, informative and highly readable social media posts.
                    You will be given a video transcript and social media platforms.
                    You will generate a social media post based on the video transcript and the social media platforms.|
                    You may search the web for up-to-date information on the topic and
                    fill in some useful details if needed""",
    model="gpt-4o-mini",
    tools=[
        generate_content,
        WebSearchTool()
    ],
    output_type=List[Post],   
)


# 
# Define helper functions
#

# Fetch transcript from a youtube video using the video ID
def get_youtube_transcript(video_id: str, languages: list = None) -> Optional[str]:
    try:
        if languages is None or len(languages) == 0:
            languages = ['en']

        ytt_api = YouTubeTranscriptApi();
        fetched_transcript = ytt_api.fetch(video_id, languages=languages)

        # concatenate all the text from snippets in the transcript
        transcript_text = " ".join(snippet.text for snippet in fetched_transcript)

        return transcript_text
    except Exception as e:
        print(f"Error fetching transcript: {str(e)}")

        from youtube_transcript_api._errors import (
            TranscriptsDisabled, 
            NoTranscriptFound,
            CouldNotRetrieveTranscript,
            VideoUnavailable,
            InvalidVideoId
        )
       
        if isinstance(e, (TranscriptsDisabled, NoTranscriptFound)):
            error_msg = f"Transcript is disabled or not found for video. {video_id} in languages: {languages}"
        elif isinstance(e, VideoUnavailable):
            error_msg = f"Video {video_id} is unavailable."
        elif isinstance(e, InvalidVideoId):
            error_msg = f"Video ID {video_id} is invalid."
        elif isinstance(e, CouldNotRetrieveTranscript):
            error_msg = f"Could not retrieve transcript for video {video_id}."
        else: error_msg = f"An unexpected error occurred: {str(e)}"

        print(f"Error: {error_msg}")
        
        raise Exception(error_msg) from e
    


# 
# Run the Agent
#

async def main():
    # video_id = "5oZIEkvnv9s"  # Example YouTube video ID
    video_id = "H2d49AZBXU8"  # Example YouTube video ID
    social_media_platforms = ["Twitter", "Facebook", "LinkedIn"]

    # Fetch the transcript
    transcript = get_youtube_transcript(video_id)

    # msg = f"Generating social media posts for video ID: {video_id} on platforms: {', '.join(social_media_platforms)}"
    # print(msg)

    msg = f"Generate a LinkedIn post and an Instagram caption based on this video transcript: {transcript}"

    


    # Prepare inputs for the agent
    input_items = [{
        "role": "user", 
        "content": msg
    }]
    

    # Run the agent
    with trace("Writing content"):
        result = await Runner.run(content_writer_agent, input_items)
        output = ItemHelpers.text_message_outputs(result.new_items)

    print("Generated social media posts:\n", output)

    # Print the generated posts
    # for post in output:
    #     print(f"Platform: {post.platform}\nContent: {post.content}\n")


if __name__ == "__main__":
    asyncio.run(main())