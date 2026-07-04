const API_BASE = "http://localhost:8000/api";

export const api = {
  /**
   * Uploads files to the backend
   */
  async uploadFiles(files) {
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
      formData.append("files", files[i]);
    }
    const response = await fetch(`${API_BASE}/documents/upload`, {
      method: "POST",
      body: formData,
    });
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || "Failed to upload files");
    }
    return response.json();
  },

  /**
   * Triggers text extraction and vector database indexing
   */
  async processDocuments(filenames = null) {
    const body = filenames ? { filenames } : {};
    const response = await fetch(`${API_BASE}/documents/process`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || "Failed to process documents");
    }
    return response.json();
  },

  /**
   * Retrieves the list of files in the upload folder with their index status
   */
  async listDocuments() {
    const response = await fetch(`${API_BASE}/documents`);
    if (!response.ok) {
      throw new Error("Failed to fetch documents list");
    }
    return response.json();
  },

  /**
   * Deletes a document from disk and vector index
   */
  async deleteDocument(filename) {
    const response = await fetch(
      `${API_BASE}/documents/${encodeURIComponent(filename)}`,
      {
        method: "DELETE",
      }
    );
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || "Failed to delete document");
    }
    return response.json();
  },

  /**
   * Sends user query with chat history and processes the SSE stream
   */
  async chatStream(query, history, onMeta, onContent, onError, onDone) {
    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query,
          history: history.map((msg) => ({
            role: msg.role,
            content: msg.content,
          })),
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Chat request failed");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        // Save the last partial line back to the buffer
        buffer = lines.pop();

        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed || !trimmed.startsWith("data: ")) continue;

          const rawData = trimmed.slice(6);
          if (rawData === "[DONE]") {
            onDone();
            return;
          }

          try {
            const parsed = JSON.parse(rawData);
            if (parsed.type === "meta") {
              onMeta(parsed);
            } else if (parsed.type === "content") {
              onContent(parsed.content);
            } else if (parsed.type === "error") {
              onError(parsed.content);
            }
          } catch (err) {
            console.error("Error parsing stream chunk:", err, rawData);
          }
        }
      }
    } catch (error) {
      onError(error.message || "Connection error occurred");
    }
  },
};
