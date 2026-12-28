async function readStream(res, show) {
  const reader = res.body.getReader();
  // ①
  const decoder = new TextDecoder();
  // ②
  let buffer = "";
  while (true) {
    // ③
    const { value, done } = await reader.read();
    if (done) break;
    // ④
    buffer += decoder.decode(value, { stream: true });
    let end;
    // ⑤
    while ((end = buffer.indexOf("\n\n")) >= 0) {
      // ⑥
      const block = buffer.slice(0, end);
      buffer = buffer.slice(end + 2);
      const line = block.split("\n").find((l) => l.startsWith("data:"));
      if (!line) continue;
      // ⑦
      const event = JSON.parse(line.slice(5));
      // ⑧
      if (event.delta?.type === "text_delta") {
        show(event.delta.text);
      }
    }
  }
}
