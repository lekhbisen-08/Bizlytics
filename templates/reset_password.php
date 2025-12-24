<?php
$con = mysqli_connect("localhost", "root", "Lleekkhh08&", "users");
$msg = "";
$email = $_GET['email'];

if (isset($_POST['reset'])) {
    $pass = password_hash($_POST['password'], PASSWORD_DEFAULT);
    mysqli_query($con, "UPDATE users SET password='$pass' WHERE email='$email'");
    $msg = "Password reset successful. Login now.";
}
?>

<!DOCTYPE html>
<html>
<head>
    <title>Reset Password | Bizlytics</title>
    <link rel="stylesheet" href="../static/style.css">
</head>
<body>

<header>
    <img src="Gemini_Generated_Image_ew82qgew82qgew82-removebg-preview.png" alt="Bizlytics Logo">
</header>

<main>
    <div class="login-container">
        <h2>Reset Password</h2>
        <p>Begin with a new password</p>

        <form method="POST">
            <div class="input-group">
                <input type="password" name="password" placeholder="New password" required>
            </div>

            <button class="button-86" name="reset">Reset Password</button>
        </form>

        <p style="color:green;"><?php echo $msg; ?></p>

        <div class="extra-links">
            <a href="login.php">Back to Login Page</a>
        </div>
    </div>
</main>

<footer>
    <p>© 2025 Bizlytics — All Rights Reserved</p>
</footer>

</body>
</html>

