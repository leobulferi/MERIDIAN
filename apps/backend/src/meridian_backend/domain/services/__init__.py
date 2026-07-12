"""Domain services: business logic and derived-quantity calculations, kept out of both
HTTP routes and the frontend (CLAUDE.md §1/§4/§7). Routes stay thin — parse the request,
call a service function, serialize the result.
"""
