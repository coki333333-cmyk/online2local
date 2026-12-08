# Online to Local
this is an alternative way to use a local endpoint with [world updater](https://github.com/coki333333-cmyk/world-updater)

the extension has no support to custom api keys or cloud endpoints. it's intentional because the extension stores data in the user's profile, and storing api keys inside user's profile usually isnt a good idea

to solve that, i decided to create myself this python script. it hosts online API directly to localhost, all you need to do is change the default endpoint from `http://127.0.0.1:5001/v1/chat/completions` to `http://127.0.0.1:5000/v1/chat/completions` in API URL of world updater

this script may not be perfect, but i really did my best to don't leak any sensitive data

Ill eventually give better instructions of usage, for now it's 
# UNDER CONSTRUCTION
