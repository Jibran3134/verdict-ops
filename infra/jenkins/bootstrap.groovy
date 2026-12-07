import jenkins.model.Jenkins
import hudson.security.HudsonPrivateSecurityRealm
import hudson.security.FullControlOnceLoggedInAuthorizationStrategy
import hudson.slaves.DumbSlave
import hudson.slaves.JNLPLauncher
import hudson.model.Node
import com.cloudbees.plugins.credentials.CredentialsScope
import com.cloudbees.plugins.credentials.SystemCredentialsProvider
import com.cloudbees.plugins.credentials.impl.UsernamePasswordCredentialsImpl
import com.cloudbees.jenkins.plugins.sshcredentials.impl.BasicSSHUserPrivateKey
import org.jenkinsci.plugins.plaincredentials.impl.FileCredentialsImpl
import com.cloudbees.plugins.credentials.SecretBytes
import org.jenkinsci.plugins.gitclient.GitHostKeyVerificationConfiguration
import org.jenkinsci.plugins.gitclient.verifier.ManuallyProvidedKeyVerificationStrategy
import hudson.plugins.git.GitSCM
import hudson.plugins.git.UserRemoteConfig
import hudson.plugins.git.BranchSpec
import org.jenkinsci.plugins.workflow.job.WorkflowJob
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import groovy.json.JsonSlurper

def j = Jenkins.get()
def root = new File('/run/bootstrap')
if (!new File(root, 'admin-password').exists()) { throw new IllegalStateException('Missing local bootstrap secrets') }
def settings = new JsonSlurper().parse(new File(root, 'settings.json'))
if (!(j.securityRealm instanceof HudsonPrivateSecurityRealm)) {
    def realm = new HudsonPrivateSecurityRealm(false)
    realm.createAccount('admin', new File(root, 'admin-password').text.trim())
    j.setSecurityRealm(realm)
}
def strategy = new FullControlOnceLoggedInAuthorizationStrategy()
strategy.setAllowAnonymousRead(false)
j.setAuthorizationStrategy(strategy)
j.setNumExecutors(0)
j.setSlaveAgentPort(-1)
jenkins.model.JenkinsLocationConfiguration.get().setUrl('http://localhost:8090/')
def credentials = SystemCredentialsProvider.getInstance().getCredentials()
def putCredential = { credential ->
    // CopyOnWriteArrayList iterators cannot remove entries during a restart.
    credentials.findAll { it.id == credential.id }.each { credentials.remove(it) }
    credentials.add(credential)
}
putCredential(new BasicSSHUserPrivateKey(CredentialsScope.GLOBAL, 'verdictops-github', 'git',
    new BasicSSHUserPrivateKey.DirectEntryPrivateKeySource(new File(root, 'github-key').text), '', 'Read-only project deploy key'))
putCredential(new UsernamePasswordCredentialsImpl(CredentialsScope.GLOBAL, 'verdictops-registry', 'Local development registry',
    'verdictops', new File(root, 'registry-password').text.trim()))
putCredential(new FileCredentialsImpl(CredentialsScope.GLOBAL, 'verdictops-kubeconfig', 'Namespace-scoped delivery identity',
    'kubeconfig.yaml', SecretBytes.fromBytes(new File(root, 'kubeconfig.yaml').bytes)))
SystemCredentialsProvider.getInstance().save()
GitHostKeyVerificationConfiguration.get().setSshHostKeyVerificationStrategy(
    new ManuallyProvidedKeyVerificationStrategy(new File(root, 'github-known-hosts').text))
GitHostKeyVerificationConfiguration.get().save()
if (!j.getNode('verdictops-agent')) {
    def launcher = new JNLPLauncher()
    launcher.setWebSocket(true)
    def node = new DumbSlave('verdictops-agent', '/home/jenkins/agent', launcher)
    node.setNumExecutors(1)
    node.setLabelString('verdictops-docker')
    node.setMode(Node.Mode.EXCLUSIVE)
    j.addNode(node)
}
new File(root, 'agent-secret').text = j.getComputer('verdictops-agent').getJnlpMac()
def job = j.getItem('verdictops')
if (!job) {
    job = j.createProject(WorkflowJob.class, 'verdictops')
}
// Delivery needs the selected branch tip, not binary evidence from every branch/history.
def refspec = "+refs/heads/${settings.branch}:refs/remotes/origin/${settings.branch}"
def cloneOptions = new hudson.plugins.git.extensions.impl.CloneOption(true, true, null, 10)
cloneOptions.setDepth(1)
cloneOptions.setHonorRefspec(true)
def scm = new GitSCM([new UserRemoteConfig(settings.repository, null, refspec, 'verdictops-github')],
    [new BranchSpec('*/' + settings.branch)], false, [], null, null, [cloneOptions])
def definition = new CpsScmFlowDefinition(scm, 'Jenkinsfile')
definition.setLightweight(false)
job.setDefinition(definition)
job.addProperty(new hudson.model.ParametersDefinitionProperty([
    new hudson.model.BooleanParameterDefinition('DEPLOY', true, 'Deliver to local development'),
    new hudson.model.BooleanParameterDefinition('RUN_NIGHTLY', false, 'Run live ingestion and evaluation'),
    new hudson.model.StringParameterDefinition('MINIMUM_RECALL', '', 'Blank uses the stored quality floor')
]))
job.setDescription('Trusted local development delivery. Bootstrap branch: ' + settings.branch + '. Switch to protected main after teammate review.')
job.save()
j.save()
println('VerdictOps bootstrap configured: authentication, read-only SCM key, scoped delivery credentials and separate agent.')
