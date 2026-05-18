import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;

public class WorkflowHttpClientDemo {
    private static final String BASE_URL = "http://127.0.0.1:8000";
    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .version(HttpClient.Version.HTTP_1_1)
            .connectTimeout(Duration.ofSeconds(10))
            .build();

    public static void main(String[] args) throws Exception {
        String videoScript = "很多新手拍视频不知道手放哪。今天教你三个万能手势。第一，双手交叉放身前。学会了吗？快去试试。";

        String storyboardResponse = postJson("/api/workflows/storyboard",
                "{\"video_script\":\"" + escapeJson(videoScript) + "\"}");
        System.out.println("storyboard response:");
        System.out.println(storyboardResponse);

        String voiceTagsResponse = postJson("/api/workflows/voice-tags",
                "{\"script_with_dialogue\":\"" + escapeJson("今天教你三个万能手势。学会了吗？") + "\"}");
        System.out.println("voice tags response:");
        System.out.println(voiceTagsResponse);

    }

    private static String postJson(String path, String requestBody) throws IOException, InterruptedException {
        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(BASE_URL + path))
                .version(HttpClient.Version.HTTP_1_1)
                .timeout(Duration.ofSeconds(30))
                .header("Content-Type", "application/json")
                .header("Accept", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(requestBody, StandardCharsets.UTF_8))
                .build();

        HttpResponse<String> response = CLIENT.send(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
        if (response.statusCode() < 200 || response.statusCode() >= 300) {
            throw new IllegalStateException("HTTP " + response.statusCode() + ": " + response.body());
        }
        return response.body();
    }

    private static String escapeJson(String value) {
        return value
                .replace("\\", "\\\\")
                .replace("\"", "\\\"")
                .replace("\r", "\\r")
                .replace("\n", "\\n");
    }
}
