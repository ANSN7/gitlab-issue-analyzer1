# Fetch and analyze GitLab issue 40
_Exported on 17/11/2025 at 16:12:24 GMT from Cursor (2.0.69)_

---

**User**

Fetch and analyze GitLab issue 40

---

**Cursor**

I'll fetch and analyze GitLab issue 40 for you.

## Analysis of GitLab Issue #40: "Multiple Codecoapps"

### **Issue Summary**

The user (dalal) is trying to deploy two separate CodecoApp instances in parallel using CAM (CODECO Application Manager), but the system architecture doesn't support multiple distinct application groups running simultaneously. When deploying a second CodecoApp, the new deployment overwrites the existing one instead of running alongside it.

### **Root Cause**

The ACM (Application and Communication Manager) is hardcoded to use:
- A single SWM application group: `acm-applicationgroup`
- A single SWM application: `acm-swm-app`

This means:
1. When a new CodecoApp is deployed, it updates the same `applications.qos-scheduler.siemens.com` CR
2. The scheduler and solver treat all CodecoApps as part of the same application group
3. New deployments overwrite previous workload specifications instead of creating separate application groups

### **Current Behavior Observed**

1. **First deployment** (`codecoappinstance4`):
   - Deploys successfully with services: `backend-v4` and `front-end-v4`
   - Pods created: `acm-swm-app-backend-v4` and `acm-swm-app-front-end-v4`

2. **Second deployment** (`codecoappinstance3`):
   - CodecoApp CRs for both instances exist
   - The `Application` CR shows only the new workload definitions (basename: `backend` and `front-end` instead of `backend-v4` and `front-end-v4`)
   - Old pods remain running but new pods don't get created
   - Buggy behavior where the application state is inconsistent

### **Technical Constraints**

- The `appName` field in CodecoApp spec is immutable (as indicated in `codecoapp_types.go`)
- The controller logic doesn't dynamically generate unique application group/app names per CodecoApp instance
- The QoS scheduler treats all workloads under the same application name, preventing parallel execution

### **Proposed Solution**

As suggested by Alka Nixon in the discussion, the workaround involves:

1. **Dynamic naming**: Generate unique SWM application and application group names based on the CodecoApp instance name
   - Example: `acm-applicationgroup-<codecoapp-name>` and `acm-swm-app-<codecoapp-name>`

2. **Code changes required** (implemented in [this commit](https://gitlab.eclipse.org/eclipse-research-labs/codeco-project/acm/-/commit/0f15461c7bd53c1af6333a2314cbc4db132551b3)):
   - Modify the controller to construct unique names for ApplicationGroup and Application CRs
   - Update reconciliation logic to handle multiple parallel application groups
   - Ensure proper owner references and labels for each distinct application group

### **Key Fields to Change**

For parallel deployment of multiple CodecoApps:
- **ApplicationGroup name**: Should be unique per CodecoApp (e.g., `acm-applicationgroup-codecoappinstance3`)
- **Application name**: Should be unique per CodecoApp (e.g., `acm-swm-app-codecoappinstance3`)
- **Service names**: Already unique in the user's YAMLs (`backend-v4`, `front-end-v4`)
- **CodecoApp metadata.name**: Already unique (`codecoappinstance3`, `codecoappinstance4`)

### **Status**

✅ **Resolved** - The fix has been implemented in commit `0f15461c` as referenced by the assignee Alka Nixon on August 13, 2025.

### **Recommendations**

1. Apply the changes from the referenced commit
2. Test with multiple CodecoApp instances to verify they deploy in parallel
3. Verify that the scheduler treats each as a distinct application group
4. Consider adding documentation for deploying multiple parallel applications

---

**User**

Save analysis and solutions discussed above to Notion

---

**Cursor**

Perfect! I've successfully saved the analysis and solution for GitLab issue #40 "Multiple Codecoapps" to Notion. The page includes:

- **Summary**: Detailed explanation of the problem where multiple CodecoApp deployments were overwriting each other due to hardcoded application group names
- **Suggestions**: The dynamic naming approach to generate unique SWM application and application group names
- **Solution Steps**: Implementation status showing the issue is resolved via commit 0f15461c, along with testing and documentation recommendations
- **Issue URL**: Direct link to the GitLab issue for reference

The Notion page is now ready for team review and reference! 📝

