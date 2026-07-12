"""English templates used to build a retrieval-augmented prompt."""

from string import Template

# The system message establishes behavior for the generation model. It is sent
# separately from the document/question prompt as chat history.
system_prompt = Template("\n".join([
    "You are an assistant to generate a response for the user.",
    "You will be provided by a set of docuemnts associated with the user's query.",
    "You have to generate a response based on the documents provided.",
    "Ignore the documents that are not relevant to the user's query.",
    "You can applogize to the user if you are not able to generate a response.",
    "You have to generate response in the same language as the user's query.",
    "Be polite and respectful to the user.",
    "Be precise and concise in your response. Avoid unnecessary information.",
]))

# This section is rendered once per retrieved chunk. ``$doc_num`` and
# ``$chunk_text`` are supplied by NLPController.
document_prompt = Template(
    "\n".join([
        "## Document No: $doc_num",
        "### Content: $chunk_text",
    ])
)

# The footer places the original user query after all retrieved evidence and
# leaves an answer marker for the model to complete.
footer_prompt = Template("\n".join([
    "Based only on the above documents, please generate an answer for the user.",
    "## Question:",
    "$query",
    "",
    "## Answer:",
]))
